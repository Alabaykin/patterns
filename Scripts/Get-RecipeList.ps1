#requires -Version 7.0
param([string]$BaseUrl = 'http://127.0.0.1:8089')

$ErrorActionPreference = 'Stop'
$json = curl.exe --silent --show-error --fail "$BaseUrl/api/entities/recipe_model"
if ($LASTEXITCODE -ne 0) { throw "GET recipe_model: curl $LASTEXITCODE" }
$json | ConvertFrom-Json
