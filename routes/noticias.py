from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.utils import secure_filename
from .database import get_db_connection
import os
from datetime import datetime

noticias_bp = Blueprint('noticias', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file, folder='noticias'):
    """Guarda una imagen y retorna el nombre del archivo"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        
        upload_path = os.path.join('static', 'uploads', folder)
        os.makedirs(upload_path, exist_ok=True)
        
        file.save(os.path.join(upload_path, filename))
        return filename
    return None

# ============== RUTAS PÚBLICAS ==============

@noticias_bp.route('/noticias')
def noticias():
    """Lista todas las noticias publicadas"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT n.*, u.nombre as autor_nombre
            FROM noticias n
            JOIN usuario u ON n.autor_id = u.id
            WHERE n.estado = 'publicado'
            ORDER BY n.fecha_publicacion DESC
        """)
        noticias = cur.fetchall()
        return render_template('noticias/noticias.html', noticias=noticias)
    except Exception as e:
        flash(f'Error al cargar noticias: {str(e)}', 'danger')
        return render_template('noticias/noticias.html', noticias=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@noticias_bp.route('/noticia/<int:id>')
def ver_noticia(id):
    """Ver detalle de una noticia"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener noticia
        cur.execute("""
            SELECT n.*, u.nombre as autor_nombre
            FROM noticias n
            JOIN usuario u ON n.autor_id = u.id
            WHERE n.id = %s AND n.estado = 'publicado'
        """, (id,))
        noticia = cur.fetchone()
        
        if not noticia:
            flash('Noticia no encontrada', 'warning')
            return redirect(url_for('noticias.noticias'))
        
        # Obtener galería
        cur.execute("SELECT * FROM galeria_noticias WHERE noticia_id = %s", (id,))
        galeria = cur.fetchall()
        
        return render_template('noticias/ver_noticia.html', noticia=noticia, galeria=galeria)
    except Exception as e:
        flash(f'Error al cargar la noticia: {str(e)}', 'danger')
        return redirect(url_for('noticias.noticias'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

# ============== RUTAS ADMINISTRATIVAS ==============

@noticias_bp.route('/admin/noticias')
def admin_noticias():
    """Panel admin - Lista todas las noticias"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT n.*, u.nombre as autor_nombre
            FROM noticias n
            JOIN usuario u ON n.autor_id = u.id
            ORDER BY n.fecha_publicacion DESC
        """)
        noticias = cur.fetchall()
        return render_template('admin/noticias/lista_noticias.html', noticias=noticias)
    except Exception as e:
        flash(f'Error al cargar noticias: {str(e)}', 'danger')
        return render_template('admin/noticias/lista_noticias.html', noticias=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@noticias_bp.route('/admin/agregar-noticia', methods=['GET', 'POST'])
def agregar_noticia():
    """Crear nueva noticia"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    if request.method == 'POST':
        try:
            titulo = request.form.get('titulo', '').strip()
            contenido = request.form.get('contenido', '').strip()
            estado = request.form.get('estado', 'borrador')
            autor_id = session['admin_id']
            
            # Validaciones
            if not titulo or not contenido:
                flash('El título y contenido son obligatorios', 'warning')
                return redirect(request.url)
            
            # Guardar imagen principal
            imagen_principal = None
            if 'imagen' in request.files:
                imagen = request.files['imagen']
                if imagen.filename:
                    imagen_principal = save_image(imagen, 'noticias')
            
            # Insertar noticia
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO noticias (titulo, contenido, imagen_principal, autor_id, estado)
                VALUES (%s, %s, %s, %s, %s)
            """, (titulo, contenido, imagen_principal, autor_id, estado))
            noticia_id = cur.lastrowid
            
            # Guardar galería
            if 'galeria' in request.files:
                galeria_files = request.files.getlist('galeria')
                for img in galeria_files:
                    if img and img.filename:
                        img_filename = save_image(img, 'noticias')
                        if img_filename:
                            cur.execute("""
                                INSERT INTO galeria_noticias (noticia_id, imagen)
                                VALUES (%s, %s)
                            """, (noticia_id, img_filename))
            
            conn.commit()
            flash('Noticia creada exitosamente', 'success')
            return redirect(url_for('noticias.admin_noticias'))
            
        except Exception as e:
            flash(f'Error al crear noticia: {str(e)}', 'danger')
            return redirect(request.url)
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()
    
    return render_template('admin/noticias/agregar_noticia.html')

@noticias_bp.route('/admin/editar-noticia/<int:id>', methods=['GET', 'POST'])
def editar_noticia(id):
    """Editar noticia existente"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        if request.method == 'POST':
            titulo = request.form.get('titulo', '').strip()
            contenido = request.form.get('contenido', '').strip()
            estado = request.form.get('estado', 'borrador')
            
            if not titulo or not contenido:
                flash('El título y contenido son obligatorios', 'warning')
                return redirect(request.url)
            
            # Obtener imagen actual
            cur.execute("SELECT imagen_principal FROM noticias WHERE id = %s", (id,))
            noticia_actual = cur.fetchone()
            imagen_principal = noticia_actual['imagen_principal'] if noticia_actual else None
            
            # Actualizar imagen si se envió una nueva
            if 'imagen' in request.files:
                imagen = request.files['imagen']
                if imagen.filename:
                    nueva_imagen = save_image(imagen, 'noticias')
                    if nueva_imagen:
                        imagen_principal = nueva_imagen
            
            # Actualizar noticia
            cur.execute("""
                UPDATE noticias 
                SET titulo=%s, contenido=%s, imagen_principal=%s, estado=%s
                WHERE id=%s
            """, (titulo, contenido, imagen_principal, estado, id))
            
            # Agregar nuevas imágenes a la galería
            if 'galeria' in request.files:
                galeria_files = request.files.getlist('galeria')
                for img in galeria_files:
                    if img and img.filename:
                        img_filename = save_image(img, 'noticias')
                        if img_filename:
                            cur.execute("""
                                INSERT INTO galeria_noticias (noticia_id, imagen)
                                VALUES (%s, %s)
                            """, (id, img_filename))
            
            conn.commit()
            flash('Noticia actualizada exitosamente', 'success')
            return redirect(url_for('noticias.admin_noticias'))
        
        # GET - Cargar datos
        cur.execute("SELECT * FROM noticias WHERE id = %s", (id,))
        noticia = cur.fetchone()
        
        if not noticia:
            flash('Noticia no encontrada', 'warning')
            return redirect(url_for('noticias.admin_noticias'))
        
        # Obtener galería
        cur.execute("SELECT * FROM galeria_noticias WHERE noticia_id = %s", (id,))
        galeria = cur.fetchall()
        
        return render_template('admin/noticias/editar_noticia.html', noticia=noticia, galeria=galeria)
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('noticias.admin_noticias'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@noticias_bp.route('/admin/eliminar-noticia/<int:id>', methods=['POST'])
def eliminar_noticia(id):
    """Eliminar noticia"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener archivos para eliminar
        cur.execute("SELECT imagen_principal FROM noticias WHERE id = %s", (id,))
        noticia = cur.fetchone()
        
        cur.execute("SELECT imagen FROM galeria_noticias WHERE noticia_id = %s", (id,))
        galeria = cur.fetchall()
        
        # Eliminar de BD (CASCADE eliminará galería automáticamente)
        cur.execute("DELETE FROM noticias WHERE id = %s", (id,))
        conn.commit()
        
        # Eliminar archivos físicos
        if noticia and noticia['imagen_principal']:
            try:
                os.remove(os.path.join('static', 'uploads', 'noticias', noticia['imagen_principal']))
            except:
                pass
        
        for img in galeria:
            try:
                os.remove(os.path.join('static', 'uploads', 'noticias', img['imagen']))
            except:
                pass
        
        flash('Noticia eliminada exitosamente', 'success')
    except Exception as e:
        flash(f'Error al eliminar noticia: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()
    
    return redirect(url_for('noticias.admin_noticias'))

@noticias_bp.route('/admin/eliminar-imagen-galeria/<int:id>', methods=['POST'])
def eliminar_imagen_galeria(id):
    """Eliminar imagen de galería"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT imagen, noticia_id FROM galeria_noticias WHERE id = %s", (id,))
        imagen = cur.fetchone()
        
        if imagen:
            cur.execute("DELETE FROM galeria_noticias WHERE id = %s", (id,))
            conn.commit()
            
            # Eliminar archivo físico
            try:
                os.remove(os.path.join('static', 'uploads', 'noticias', imagen['imagen']))
            except:
                pass
            
            flash('Imagen eliminada', 'success')
            return redirect(url_for('noticias.editar_noticia', id=imagen['noticia_id']))
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()
    
    return redirect(url_for('noticias.admin_noticias'))