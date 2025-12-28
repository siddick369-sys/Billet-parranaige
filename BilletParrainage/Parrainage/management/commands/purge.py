from django.core.management.base import BaseCommand
from Parrainage.task import purge_blocages_expirés

class Command(BaseCommand):
    help = "Exécute le nettoyage manuel des blocages expirés"

    def handle(self, *args, **kwargs):
        result = purge_blocages_expirés()
        self.stdout.write(self.style.SUCCESS(result))
        
        
        
        
        
        
        
        