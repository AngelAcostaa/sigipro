from flask import Flask, render_template
from routes.config import Config
from routes import auth, admin, foro, noticias, proyectos, modulo, main, institucional, usuarios, admin_foro
from babel.dates import format_date as babel_format_date

# Crear la aplicación Flask
app = Flask(__name__)
app.config.from_object(Config)


# Registrar blueprints
app.register_blueprint(auth.auth_bp)
app.register_blueprint(admin.admin_bp)
app.register_blueprint(foro.foro_bp)
app.register_blueprint(noticias.noticias_bp)
app.register_blueprint(proyectos.proyectos_bp)
app.register_blueprint(modulo.modulo_bp)
app.register_blueprint(main.main_bp)
app.register_blueprint(institucional.institucional_bp)
app.register_blueprint(usuarios.usuarios_bp)
app.register_blueprint(admin_foro.admin_foro_bp)

# Ruta principal que usa datos dinámicos de la BD
@app.route('/')
def index():
    from routes.utils import get_proyectos_destacados, get_noticias_recientes, get_testimonios
    
    proyectos_destacados = get_proyectos_destacados(limit=3)
    noticias_recientes = get_noticias_recientes(limit=3)
    testimonios = get_testimonios()
    
    return render_template('index.html', 
                         proyectos_destacados=proyectos_destacados,
                         noticias_recientes=noticias_recientes,
                         testimonios=testimonios)



# Manejo de errores
@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('errors/500.html'), 500

@app.template_filter('es_fecha')
def es_fecha(value, fmt="d 'de' MMMM 'de' yyyy"):
        if value is None:
            return ''
        try:
            return babel_format_date(value, format=fmt, locale='es')
        except Exception:
            return str(value)

if __name__ == '__main__':
    app.run(debug=True)