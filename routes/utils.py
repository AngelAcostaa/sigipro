from datetime import datetime
from flask import url_for
from .database import get_db_connection

def get_proyectos_destacados(limit=3):
    """Retorna proyectos destacados desde la base de datos"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, u.nombre as responsable_nombre
            FROM proyectos p
            LEFT JOIN usuario u ON p.responsable_id = u.id
            WHERE p.estado IN ('activo', 'completado')
            ORDER BY p.fecha_inicio DESC
            LIMIT %s
        """, (limit,))
        proyectos = cur.fetchall()
        
        # Mapear estados a colores de Bootstrap
        estado_colores = {
            'activo': 'primary',
            'completado': 'success',
            'cancelado': 'danger'
        }
        
        # Formatear proyectos
        proyectos_formateados = []
        for p in proyectos:
            imagen_url = url_for('static', filename=f"uploads/proyectos/{p['imagen_principal']}") if p['imagen_principal'] else url_for('static', filename='images/default-project.jpg')
            
            proyectos_formateados.append({
                'id': p['id'],
                'titulo': p['nombre'],
                'descripcion': p['descripcion'] or '',
                'estado': p['estado'],
                'estado_color': estado_colores.get(p['estado'], 'secondary'),
                'imagen': imagen_url,
                'responsable': p['responsable_nombre']
            })
        
        return proyectos_formateados
    except Exception as e:
        print(f"Error al obtener proyectos: {e}")
        # Retornar lista vacía en caso de error
        return []
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

def get_noticias_recientes(limit=3):
    """Retorna noticias recientes desde la base de datos"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT n.*, u.nombre as autor_nombre
            FROM noticias n
            JOIN usuario u ON n.autor_id = u.id
            WHERE n.estado = 'publicado'
            ORDER BY n.fecha_publicacion DESC
            LIMIT %s
        """, (limit,))
        noticias = cur.fetchall()
        
        # Formatear noticias
        noticias_formateadas = []
        for n in noticias:
            imagen_url = url_for('static', filename=f"uploads/noticias/{n['imagen_principal']}") if n['imagen_principal'] else url_for('static', filename='images/default-news.jpg')
            
            noticias_formateadas.append({
                'id': n['id'],
                'titulo': n['titulo'],
                'contenido': n['contenido'],
                'fecha_publicacion': n['fecha_publicacion'],
                'imagen': imagen_url,
                'autor_nombre': n['autor_nombre']
            })
        
        return noticias_formateadas
    except Exception as e:
        print(f"Error al obtener noticias: {e}")
        return []
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

def get_testimonios():
    """Retorna testimonios para la página de inicio"""
    # Por ahora mantener testimonios estáticos
    # Podrías crear una tabla 'testimonios' en el futuro
    return [
        {
            'nombre': 'María González',
            'comunidad': 'Comunidad Indígena',
            'mensaje': 'Este proyecto ha transformado positivamente nuestra comunidad.',
            'foto': None
        },
        {
            'nombre': 'Carlos Mendoza',
            'comunidad': 'Comunidad Local',
            'mensaje': 'Gracias al apoyo recibido, hemos podido preservar nuestras tradiciones.',
            'foto': None
        }
    ]