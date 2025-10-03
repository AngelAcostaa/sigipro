from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from .database import get_db_connection
import os
from datetime import datetime

proyectos_bp = Blueprint('proyectos', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file, folder='proyectos'):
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

@proyectos_bp.route('/proyectos')
def proyectos():
    """Lista todos los proyectos"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, u.nombre as responsable_nombre
            FROM proyectos p
            LEFT JOIN usuario u ON p.responsable_id = u.id
            ORDER BY p.fecha_inicio DESC
        """)
        proyectos = cur.fetchall()
        return render_template('proyects/proyectos.html', proyectos=proyectos)
    except Exception as e:
        flash(f'Error al cargar proyectos: {str(e)}', 'danger')
        return render_template('proyects/proyectos.html', proyectos=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@proyectos_bp.route('/proyecto/<int:id>')
def ver_proyecto(id):
    """Ver detalle de un proyecto"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, u.nombre as responsable_nombre
            FROM proyectos p
            LEFT JOIN usuario u ON p.responsable_id = u.id
            WHERE p.id = %s
        """, (id,))
        proyecto = cur.fetchone()
        
        if not proyecto:
            flash('Proyecto no encontrado', 'warning')
            return redirect(url_for('proyectos.proyectos'))
        
        return render_template('proyects/ver_proyecto.html', proyecto=proyecto)
    except Exception as e:
        flash(f'Error al cargar el proyecto: {str(e)}', 'danger')
        return redirect(url_for('proyectos.proyectos'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

# ============== RUTAS ADMINISTRATIVAS ==============

@proyectos_bp.route('/admin/proyectos')
def admin_proyectos():
    """Panel admin - Lista todos los proyectos"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, u.nombre as responsable_nombre
            FROM proyectos p
            LEFT JOIN usuario u ON p.responsable_id = u.id
            ORDER BY p.fecha_inicio DESC
        """)
        proyectos = cur.fetchall()
        return render_template('admin/proyectos/lista_proyectos.html', proyectos=proyectos)
    except Exception as e:
        flash(f'Error al cargar proyectos: {str(e)}', 'danger')
        return render_template('admin/proyectos/lista_proyectos.html', proyectos=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@proyectos_bp.route('/admin/agregar-proyecto', methods=['GET', 'POST'])
def agregar_proyecto():
    """Crear nuevo proyecto"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    if request.method == 'POST':
        try:
            nombre = request.form.get('nombre', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            estado = request.form.get('estado', 'activo')
            fecha_inicio = request.form.get('fecha_inicio')
            fecha_fin = request.form.get('fecha_fin') or None
            responsable_id = request.form.get('responsable_id') or session['admin_id']
            
            # Validaciones
            if not nombre:
                flash('El nombre del proyecto es obligatorio', 'warning')
                return redirect(request.url)
            
            # Guardar imagen
            imagen_principal = None
            if 'imagen' in request.files:
                imagen = request.files['imagen']
                if imagen.filename:
                    imagen_principal = save_image(imagen, 'proyectos')
            
            # Insertar proyecto
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO proyectos 
                (nombre, descripcion, imagen_principal, estado, responsable_id, fecha_inicio, fecha_fin)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (nombre, descripcion, imagen_principal, estado, responsable_id, fecha_inicio, fecha_fin))
            
            conn.commit()
            flash('Proyecto creado exitosamente', 'success')
            return redirect(url_for('proyectos.admin_proyectos'))
            
        except Exception as e:
            flash(f'Error al crear proyecto: {str(e)}', 'danger')
            return redirect(request.url)
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()
    
    # GET - Obtener usuarios para asignar responsable
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, nombre FROM usuario WHERE admin = 1")
        usuarios = cur.fetchall()
        return render_template('admin/proyectos/agregar_proyecto.html', usuarios=usuarios)
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return render_template('admin/proyectos/agregar_proyecto.html', usuarios=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@proyectos_bp.route('/admin/editar-proyecto/<int:id>', methods=['GET', 'POST'])
def editar_proyecto(id):
    """Editar proyecto existente"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        if request.method == 'POST':
            nombre = request.form.get('nombre', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            estado = request.form.get('estado', 'activo')
            fecha_inicio = request.form.get('fecha_inicio')
            fecha_fin = request.form.get('fecha_fin') or None
            responsable_id = request.form.get('responsable_id')
            
            if not nombre:
                flash('El nombre del proyecto es obligatorio', 'warning')
                return redirect(request.url)
            
            # Obtener imagen actual
            cur.execute("SELECT imagen_principal FROM proyectos WHERE id = %s", (id,))
            proyecto_actual = cur.fetchone()
            imagen_principal = proyecto_actual['imagen_principal'] if proyecto_actual else None
            
            # Actualizar imagen si se envió una nueva
            if 'imagen' in request.files:
                imagen = request.files['imagen']
                if imagen.filename:
                    nueva_imagen = save_image(imagen, 'proyectos')
                    if nueva_imagen:
                        imagen_principal = nueva_imagen
            
            # Actualizar proyecto
            cur.execute("""
                UPDATE proyectos 
                SET nombre=%s, descripcion=%s, imagen_principal=%s, estado=%s, 
                    responsable_id=%s, fecha_inicio=%s, fecha_fin=%s
                WHERE id=%s
            """, (nombre, descripcion, imagen_principal, estado, responsable_id, 
                  fecha_inicio, fecha_fin, id))
            
            conn.commit()
            flash('Proyecto actualizado exitosamente', 'success')
            return redirect(url_for('proyectos.admin_proyectos'))
        
        # GET - Cargar datos
        cur.execute("SELECT * FROM proyectos WHERE id = %s", (id,))
        proyecto = cur.fetchone()
        
        if not proyecto:
            flash('Proyecto no encontrado', 'warning')
            return redirect(url_for('proyectos.admin_proyectos'))
        
        # Obtener usuarios
        cur.execute("SELECT id, nombre FROM usuario WHERE admin = 1")
        usuarios = cur.fetchall()
        
        return render_template('admin/proyectos/editar_proyecto.html', 
                             proyecto=proyecto, usuarios=usuarios)
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('proyectos.admin_proyectos'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@proyectos_bp.route('/admin/eliminar-proyecto/<int:id>', methods=['POST'])
def eliminar_proyecto(id):
    """Eliminar proyecto"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener imagen para eliminar
        cur.execute("SELECT imagen_principal FROM proyectos WHERE id = %s", (id,))
        proyecto = cur.fetchone()
        
        # Eliminar de BD
        cur.execute("DELETE FROM proyectos WHERE id = %s", (id,))
        conn.commit()
        
        # Eliminar archivo físico
        if proyecto and proyecto['imagen_principal']:
            try:
                os.remove(os.path.join('static', 'uploads', 'proyectos', proyecto['imagen_principal']))
            except:
                pass
        
        flash('Proyecto eliminado exitosamente', 'success')
    except Exception as e:
        flash(f'Error al eliminar proyecto: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()
    
    return redirect(url_for('proyectos.admin_proyectos'))