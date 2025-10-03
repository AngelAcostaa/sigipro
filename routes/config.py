class Config:
    import os
    """Configuración de la aplicación"""
    SECRET_KEY = 'secretkey'  # CAMBIAR EN PRODUCCIÓN
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads', 'profiles')
    
    # Configuración de base de datos
    DB_CONFIG = {
        'host': 'localhost',
        'user': 'root',
        'password': '',
        'charset': 'utf8mb4',
        'use_unicode': True,
        'database': 'sigic'
        
    }