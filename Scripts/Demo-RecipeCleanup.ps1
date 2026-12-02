#requires -Version 7.0
# Запуск на свежих демонстрационных данных: .\Scripts\Demo-RecipeCleanup.ps1
param(
    [string]$BaseUrl = 'http://127.0.0.1:8089',
    [string]$IngredientName = 'Сливочное масло'
)

$ErrorActionPreference = 'Stop'
$since = [DateTimeOffset]::UtcNow.ToString('o')

function Show-Composition($recipes) {
    foreach ($recipe in $recipes) {
        $names = foreach ($row in $recipe.rows) { $row.nomenclature.name }
        "$($recipe.name): $($names -join ', ')"
    }
}

"GET $BaseUrl/api/entities/recipe_model"
$before = @(& "$PSScriptRoot/Get-RecipeList.ps1" -BaseUrl $BaseUrl)
Show-Composition $before
$rows = foreach ($recipe in $before) { $recipe.rows }
$ingredient = $rows.nomenclature | Where-Object name -eq $IngredientName | Select-Object -First 1
if (-not $ingredient) { throw "В составе рецептов отсутствует ингредиент '$IngredientName'." }

$url = "$BaseUrl/api/entities/nomenclature_model/$([uri]::EscapeDataString($ingredient.id))"
"DELETE $url ($IngredientName)"
$status = curl.exe --silent --show-error --fail-with-body --request DELETE --write-out '%{http_code}' $url
if ($LASTEXITCODE -ne 0 -or $status -ne '204') { throw "DELETE: $status" }
"HTTP $status"

"GET $BaseUrl/api/entities/recipe_model"
$after = @(& "$PSScriptRoot/Get-RecipeList.ps1" -BaseUrl $BaseUrl)
Show-Composition $after
if ($before.Count -ne $after.Count) { throw 'Изменилось количество рецептов.' }
foreach ($recipe in $before) {
    $current = $after | Where-Object id -eq $recipe.id
    $expected = @($recipe.rows | Where-Object { $_.nomenclature.id -cne $ingredient.id })
    if (-not $current -or (ConvertTo-Json @($expected.id) -Compress) -cne (ConvertTo-Json @($current.rows.id) -Compress)) {
        throw "Состав рецепта '$($recipe.name)' не совпал с ожидаемым."
    }
}

"GET $BaseUrl/api/logs (CRUD, INFO)"
$json = curl.exe --silent --show-error --fail --get "$BaseUrl/api/logs" --data-urlencode "date_from=$since" --data 'subsystem=CRUD' --data 'level=INFO' --data 'order=asc'
if ($LASTEXITCODE -ne 0) { throw "GET logs: curl $LASTEXITCODE" }
$entries = ($json | ConvertFrom-Json) | Where-Object {
    ($_.operation -eq 'UPDATE' -and $_.message.Contains("($($ingredient.id))")) -or
    ($_.operation -eq 'DELETE' -and $_.target -ceq "nomenclature_model/$($ingredient.id)")
}
foreach ($entry in $entries) { $entry | ConvertTo-Json -Compress }
$changed = @($before | Where-Object { $ingredient.id -cin $_.rows.nomenclature.id })
if (@($entries).Count -ne $changed.Count + 1) { throw 'В журнале отсутствуют ожидаемые записи.' }
