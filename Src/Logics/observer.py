from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.validator import validator

class observer:
    # Список наблюдателей
    handlers: list[abstract_abservable] = []


    """
    Добавить под наблюдение
    """    
    @staticmethod
    def add( sourse: abstract_abservable ) -> None:
        validator.validate( sourse, abstract_abservable)
        
        for handler in observer.handlers:
            if handler == sourse:
                return

        observer.handlers.append( sourse )

    """
    Удалить из под наблюдения
    """
    @staticmethod
    def delete( sourse: abstract_abservable ) -> None:
        validator.validate( sourse, abstract_abservable)
                
        for handler in observer.handlers:
            if handler == sourse:
                observer.handlers.remove ( handler )
                return


    """
    Вызвать сообщение
    """
    @staticmethod
    def create( event_types:str, params:object = None ) -> None:
        for handler in observer.handlers.copy():
            if handler is not None:
                handler.handler( event_types, params )


