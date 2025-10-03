from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, session, send_file
import os
from datetime import datetime
from werkzeug.utils import secure_filename
from .database import get_db_connection

modulo_bp = Blueprint('modulo', __name__)

# Configuración para subida de archivos
UPLOAD_FOLDER = 'static/uploads/guias'
ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============== RUTAS PÚBLICAS ==============

@modulo_bp.route('/modulo-educativo')
def modulo_educativo():
    """Página principal del módulo educativo"""
    if 'user_id' not in session:
        flash('Debes iniciar sesión para acceder al módulo educativo', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener estadísticas
        cur.execute("SELECT COUNT(*) as total FROM guias_educativas")
        total_guias = cur.fetchone()['total']
        
        cur.execute("SELECT COUNT(*) as total FROM videos")
        total_videos = cur.fetchone()['total']
        
        # Las preguntas siguen siendo estáticas por ahora
        total_preguntas = 15
        
        return render_template('institucional/modulo.html', 
                             total_preguntas=total_preguntas,
                             total_guias=total_guias,
                             total_videos=total_videos)
    except Exception as e:
        flash(f'Error al cargar el módulo: {str(e)}', 'danger')
        return render_template('institucional/modulo.html', 
                             total_preguntas=0, total_guias=0, total_videos=0)
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

# ============== APIs PARA OBTENER DATOS ==============

@modulo_bp.route('/api/guias')
def obtener_guias():
    """API para obtener lista de guías desde la BD"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT g.*, u.nombre as autor_nombre
            FROM guias_educativas g
            LEFT JOIN usuario u ON g.autor_id = u.id
            ORDER BY g.fecha_creacion DESC
        """)
        guias = cur.fetchall()
        
        guias_formateadas = []
        for guia in guias:
            guias_formateadas.append({
                'id': guia['id'],
                'titulo': guia['titulo'],
                'categoria': guia['categoria'] or 'general',
                'archivo': guia['archivo_pdf'],
                'fecha_formateada': guia['fecha_creacion'].strftime('%d/%m/%Y'),
                'autor_nombre': guia['autor_nombre'] or 'Sistema',
                'tamano_formateado': 'PDF'
            })
        
        return jsonify({
            'success': True,
            'guias': guias_formateadas,
            'total': len(guias_formateadas)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'mensaje': f'Error al obtener guías: {str(e)}'
        }), 500
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@modulo_bp.route('/api/videos')
def obtener_videos():
    """API para obtener lista de videos desde la BD"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT v.*, u.nombre as autor_nombre
            FROM videos v
            LEFT JOIN usuario u ON v.autor_id = u.id
            ORDER BY v.fecha_publicacion DESC
        """)
        videos = cur.fetchall()
        
        videos_formateados = []
        for video in videos:
            videos_formateados.append({
                'id': video['id'],
                'titulo': video['titulo'],
                'descripcion': video['descripcion'] or '',
                'url': video['url_video'],
                'duracion': 'Video educativo',
                'autor_nombre': video['autor_nombre'] or 'Sistema'
            })
        
        return jsonify({
            'success': True,
            'videos': videos_formateados,
            'total': len(videos_formateados)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'mensaje': f'Error al obtener videos: {str(e)}'
        }), 500
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@modulo_bp.route('/api/descargar-guia/<int:guia_id>')
def descargar_guia(guia_id):
    """API para descargar una guía específica"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT archivo_pdf, titulo FROM guias_educativas WHERE id = %s", (guia_id,))
        guia = cur.fetchone()
        
        if not guia or not guia['archivo_pdf']:
            return jsonify({
                'success': False,
                'mensaje': 'Guía no encontrada'
            }), 404
        
        archivo_path = os.path.join(UPLOAD_FOLDER, guia['archivo_pdf'])
        
        if not os.path.exists(archivo_path):
            return jsonify({
                'success': False,
                'mensaje': 'Archivo no encontrado en el servidor'
            }), 404
        
        return send_file(archivo_path, as_attachment=True, download_name=f"{guia['titulo']}.pdf")
        
    except Exception as e:
        return jsonify({
            'success': False,
            'mensaje': f'Error al descargar guía: {str(e)}'
        }), 500
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

# Base de datos estática de preguntas (mantenida para compatibilidad)
PREGUNTAS = {
    'cultura': [
        {
            'id': 1,
            'pregunta': "¿Cómo interpretan los Arhuacos el concepto de 'Ley de Origen' y cómo rige su vida cotidiana?",
            'opciones': [
                {'texto': "Es un conjunto de reglas escritas que deben seguirse al pie de la letra", 'es_correcta': False},
                {'texto': "Es un sistema de conocimiento ancestral que guía su relación con la naturaleza y la comunidad", 'es_correcta': True},
                {'texto': "Son tradiciones antiguas que ya no tienen relevancia en la actualidad", 'es_correcta': False}
            ],
            'explicacion': "La Ley de Origen es el fundamento de la cultura Arhuaca, un sistema de conocimiento que rige su relación con la naturaleza, la comunidad y el universo, transmitido por los Mamos."
        },
        {
            'id': 2,
            'pregunta': "¿Qué papel juegan los Mamos en la transmisión del conocimiento espiritual y la toma de decisiones comunitarias?",
            'opciones': [
                {'texto': "Son líderes políticos que toman decisiones unilaterales", 'es_correcta': False},
                {'texto': "Son guías espirituales que interpretan la Ley de Origen y orientan a la comunidad", 'es_correcta': True},
                {'texto': "Son ancianos sin un rol activo en la comunidad actual", 'es_correcta': False}
            ],
            'explicacion': "Los Mamos son autoridades espirituales que interpretan la Ley de Origen, guían a la comunidad y toman decisiones basadas en su sabiduría ancestral."
        },
        {
            'id': 3,
            'pregunta': "¿Por qué el algodón es considerado un elemento sagrado en su artesanía y vestimenta?",
            'opciones': [
                {'texto': "Porque es fácil de conseguir y trabajar", 'es_correcta': False},
                {'texto': "Porque representa la conexión entre la Madre Tierra y el pensamiento puro", 'es_correcta': True},
                {'texto': "Porque es resistente al clima de la Sierra Nevada", 'es_correcta': False}
            ],
            'explicacion': "El algodón es símbolo de pureza y pensamiento, usado en rituales y tejidos sagrados por los Arhuacos, representando la conexión con la Madre Tierra."
        },
        {
            'id': 4,
            'pregunta': "¿Cómo interpretan los Arhuacos los sueños como herramienta de guía espiritual y toma de decisiones?",
            'opciones': [
                {'texto': "Los consideran mensajes espirituales importantes que guían sus decisiones", 'es_correcta': True},
                {'texto': "Son solo experiencias aleatorias sin significado especial", 'es_correcta': False},
                {'texto': "Son vistos como supersticiones sin relevancia en la vida diaria", 'es_correcta': False}
            ],
            'explicacion': "Los sueños son considerados mensajes de los espíritus y ancestros, que los Mamos interpretan para guiar a la comunidad en la toma de decisiones importantes."
        }
    ],
    'practicas': [
        {
            'id': 5,
            'pregunta': "¿Por qué el poporo es un objeto sagrado para los Arhuacos y qué simboliza su uso en rituales?",
            'opciones': [
                {'texto': "Es un simple recipiente para guardar hojas de coca", 'es_correcta': False},
                {'texto': "Simboliza el útero femenino y la continuidad de la vida", 'es_correcta': True},
                {'texto': "Es un objeto decorativo sin mayor significado", 'es_correcta': False}
            ],
            'explicacion': "El poporo es un objeto ritual que representa el útero femenino y la continuidad de la vida. Su uso en rituales con hojas de coca y conchas molidas simboliza la armonía y el equilibrio cósmico."
        },
        {
            'id': 6,
            'pregunta': "¿Cómo se elaboran las mochilas Arhuacas y qué significan sus diseños y colores?",
            'opciones': [
                {'texto': "Son tejidas a mano con diseños que representan elementos de la naturaleza y la cosmovisión Arhuaca", 'es_correcta': True},
                {'texto': "Son compradas en el mercado con diseños modernos", 'es_correcta': False},
                {'texto': "Son hechas con máquinas de tejer industriales", 'es_correcta': False}
            ],
            'explicacion': "Las mochilas Arhuacas son tejidas a mano por las mujeres, con diseños que representan elementos de la naturaleza y la cosmovisión de su pueblo. Cada color y patrón tiene un significado espiritual y cultural profundo."
        },
        {
            'id': 7,
            'pregunta': "¿Cómo se prepara física y espiritualmente un joven Arhuaco para convertirse en Mamo?",
            'opciones': [
                {'texto': "Asistiendo a una universidad occidental", 'es_correcta': False},
                {'texto': "A través de un riguroso entrenamiento espiritual en las montañas sagradas", 'es_correcta': True},
                {'texto': "Participando en concursos de conocimiento", 'es_correcta': False}
            ],
            'explicacion': "Los futuros Mamos son seleccionados desde niños y pasan por un largo período de aislamiento en las montañas sagradas, donde aprenden los secretos de la naturaleza, la medicina tradicional y la sabiduría ancestral."
        },
        {
            'id': 8,
            'pregunta': "¿Qué papel juegan los cantos tradicionales (Iku) en los rituales de sanación?",
            'opciones': [
                {'texto': "Son solo entretenimiento durante las ceremonias", 'es_correcta': False},
                {'texto': "Son herramientas poderosas para la sanación física y espiritual", 'es_correcta': True},
                {'texto': "Son canciones populares sin propósito específico", 'es_correcta': False}
            ],
            'explicacion': "Los cantos tradicionales Iku son considerados herramientas poderosas de sanación que conectan al individuo con las fuerzas espirituales y ayudan a restaurar el equilibrio energético."
        }
    ],
    'sagrado': [
        {
            'id': 9,
            'pregunta': "¿Qué estrategias ha implementado el pueblo Arhuaco para defender su territorio ante proyectos extractivos?",
            'opciones': [
                {'texto': "Han abandonado sus territorios tradicionales", 'es_correcta': False},
                {'texto': "Han establecido sistemas de vigilancia comunitaria y acciones legales", 'es_correcta': True},
                {'texto': "Han permitido el ingreso de empresas mineras con ciertas condiciones", 'es_correcta': False}
            ],
            'explicacion': "Los Arhuacos han implementado diversas estrategias como la creación de guardias indígenas, acciones legales, y la difusión de su situación a nivel internacional para proteger sus territorios sagrados."
        },
        {
            'id': 10,
            'pregunta': "¿Cómo funciona su gobierno propio y qué rol juegan las guardias indígenas en la protección de la Sierra Nevada?",
            'opciones': [
                {'texto': "No tienen un sistema organizado de gobierno", 'es_correcta': False},
                {'texto': "Tienen una estructura de gobierno tradicional que incluye Mamos y autoridades comunitarias", 'es_correcta': True},
                {'texto': "Siguen las mismas leyes del gobierno colombiano sin adaptaciones", 'es_correcta': False}
            ],
            'explicacion': "Los Arhuacos tienen un sistema de gobierno propio basado en la Ley de Origen, donde los Mamos son las máximas autoridades espirituales y las decisiones se toman en asambleas comunitarias."
        }
    ]
}

@modulo_bp.route('/api/preguntas/<categoria>')
def obtener_preguntas(categoria):
    """API para obtener preguntas por categoría"""
    try:
        preguntas = PREGUNTAS.get(categoria, [])
        return jsonify({
            'success': True,
            'preguntas': preguntas,
            'categoria': categoria,
            'total': len(preguntas)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'mensaje': f'Error al obtener preguntas: {str(e)}'
        }), 500

@modulo_bp.route('/api/responder-pregunta', methods=['POST'])
def responder_pregunta():
    """API para procesar respuesta a una pregunta"""
    try:
        data = request.get_json()
        pregunta_id = data.get('pregunta_id')
        opcion_seleccionada = data.get('opcion_seleccionada')
        categoria = data.get('categoria')
        
        # Buscar la pregunta
        preguntas_categoria = PREGUNTAS.get(categoria, [])
        pregunta = next((p for p in preguntas_categoria if p['id'] == pregunta_id), None)
        
        if not pregunta:
            return jsonify({
                'success': False,
                'mensaje': 'Pregunta no encontrada'
            }), 404
        
        # Verificar respuesta
        if opcion_seleccionada >= len(pregunta['opciones']):
            return jsonify({
                'success': False,
                'mensaje': 'Opción inválida'
            }), 400
        
        es_correcta = pregunta['opciones'][opcion_seleccionada]['es_correcta']
        respuesta_correcta_idx = next(i for i, op in enumerate(pregunta['opciones']) if op['es_correcta'])
        
        return jsonify({
            'success': True,
            'es_correcta': es_correcta,
            'respuesta_correcta': respuesta_correcta_idx,
            'explicacion': pregunta['explicacion'],
            'opcion_seleccionada': opcion_seleccionada
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'mensaje': f'Error al procesar respuesta: {str(e)}'
        }), 500

# ============== RUTAS ADMINISTRATIVAS ==============

@modulo_bp.route('/admin/modulo-educativo')
def admin_modulo():
    """Panel admin del módulo educativo"""
    if 'admin_id' not in session:
        flash('Debes iniciar sesión como administrador', 'warning')
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener guías
        cur.execute("""
            SELECT g.*, u.nombre as autor_nombre
            FROM guias_educativas g
            LEFT JOIN usuario u ON g.autor_id = u.id
            ORDER BY g.fecha_creacion DESC
        """)
        guias = cur.fetchall()
        
        # Obtener videos
        cur.execute("""
            SELECT v.*, u.nombre as autor_nombre
            FROM videos v
            LEFT JOIN usuario u ON v.autor_id = u.id
            ORDER BY v.fecha_publicacion DESC
        """)
        videos = cur.fetchall()
        
        return render_template('admin/modulo/index.html', guias=guias, videos=videos)
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return render_template('admin/modulo/index.html', guias=[], videos=[])
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@modulo_bp.route('/admin/agregar-guia', methods=['GET', 'POST'])
def agregar_guia():
    """Agregar nueva guía educativa"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    if request.method == 'POST':
        try:
            titulo = request.form.get('titulo', '').strip()
            contenido = request.form.get('contenido', '').strip()
            categoria = request.form.get('categoria', 'general')
            autor_id = session['admin_id']
            
            if not titulo:
                flash('El título es obligatorio', 'warning')
                return redirect(request.url)
            
            # Subir archivo PDF
            archivo_pdf = None
            if 'archivo' in request.files:
                archivo = request.files['archivo']
                if archivo and archivo.filename and allowed_file(archivo.filename):
                    filename = secure_filename(archivo.filename)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    archivo_pdf = f"{timestamp}_{filename}"
                    
                    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
                    archivo.save(os.path.join(UPLOAD_FOLDER, archivo_pdf))
            
            # Insertar en BD
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO guias_educativas 
                (titulo, contenido, archivo_pdf, categoria, autor_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (titulo, contenido, archivo_pdf, categoria, autor_id))
            conn.commit()
            
            flash('Guía agregada exitosamente', 'success')
            return redirect(url_for('modulo.admin_modulo'))
            
        except Exception as e:
            flash(f'Error al agregar guía: {str(e)}', 'danger')
            return redirect(request.url)
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()
    
    return render_template('admin/modulo/agregar_guia.html')

@modulo_bp.route('/admin/editar-guia/<int:id>', methods=['GET', 'POST'])
def editar_guia(id):
    """Editar guía educativa"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        if request.method == 'POST':
            titulo = request.form.get('titulo', '').strip()
            contenido = request.form.get('contenido', '').strip()
            categoria = request.form.get('categoria', 'general')
            
            if not titulo:
                flash('El título es obligatorio', 'warning')
                return redirect(request.url)
            
            # Obtener archivo actual
            cur.execute("SELECT archivo_pdf FROM guias_educativas WHERE id = %s", (id,))
            guia_actual = cur.fetchone()
            archivo_pdf = guia_actual['archivo_pdf'] if guia_actual else None
            
            # Actualizar archivo si se subió uno nuevo
            if 'archivo' in request.files:
                archivo = request.files['archivo']
                if archivo and archivo.filename and allowed_file(archivo.filename):
                    filename = secure_filename(archivo.filename)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    nuevo_archivo = f"{timestamp}_{filename}"
                    
                    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
                    archivo.save(os.path.join(UPLOAD_FOLDER, nuevo_archivo))
                    archivo_pdf = nuevo_archivo
            
            # Actualizar en BD
            cur.execute("""
                UPDATE guias_educativas 
                SET titulo=%s, contenido=%s, archivo_pdf=%s, categoria=%s
                WHERE id=%s
            """, (titulo, contenido, archivo_pdf, categoria, id))
            conn.commit()
            
            flash('Guía actualizada exitosamente', 'success')
            return redirect(url_for('modulo.admin_modulo'))
        
        # GET - Cargar datos
        cur.execute("SELECT * FROM guias_educativas WHERE id = %s", (id,))
        guia = cur.fetchone()
        
        if not guia:
            flash('Guía no encontrada', 'warning')
            return redirect(url_for('modulo.admin_modulo'))
        
        return render_template('admin/modulo/editar_guia.html', guia=guia)
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('modulo.admin_modulo'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@modulo_bp.route('/admin/eliminar-guia/<int:id>', methods=['POST'])
def eliminar_guia(id):
    """Eliminar guía educativa"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Obtener archivo para eliminar
        cur.execute("SELECT archivo_pdf FROM guias_educativas WHERE id = %s", (id,))
        guia = cur.fetchone()
        
        # Eliminar de BD
        cur.execute("DELETE FROM guias_educativas WHERE id = %s", (id,))
        conn.commit()
        
        # Eliminar archivo físico
        if guia and guia['archivo_pdf']:
            try:
                os.remove(os.path.join(UPLOAD_FOLDER, guia['archivo_pdf']))
            except:
                pass
        
        flash('Guía eliminada exitosamente', 'success')
    except Exception as e:
        flash(f'Error al eliminar guía: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()
    
    return redirect(url_for('modulo.admin_modulo'))

@modulo_bp.route('/admin/agregar-video', methods=['GET', 'POST'])
def agregar_video():
    """Agregar nuevo video educativo"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    if request.method == 'POST':
        try:
            titulo = request.form.get('titulo', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            url_video = request.form.get('url_video', '').strip()
            categoria = request.form.get('categoria', 'general')
            autor_id = session['admin_id']
            
            if not titulo or not url_video:
                flash('El título y URL del video son obligatorios', 'warning')
                return redirect(request.url)
            
            # Insertar en BD
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO videos 
                (titulo, descripcion, url_video, categoria, autor_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (titulo, descripcion, url_video, categoria, autor_id))
            conn.commit()
            
            flash('Video agregado exitosamente', 'success')
            return redirect(url_for('modulo.admin_modulo'))
            
        except Exception as e:
            flash(f'Error al agregar video: {str(e)}', 'danger')
            return redirect(request.url)
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()
    
    return render_template('admin/modulo/agregar_video.html')

@modulo_bp.route('/admin/editar-video/<int:id>', methods=['GET', 'POST'])
def editar_video(id):
    """Editar video educativo"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        if request.method == 'POST':
            titulo = request.form.get('titulo', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            url_video = request.form.get('url_video', '').strip()
            categoria = request.form.get('categoria', 'general')
            
            if not titulo or not url_video:
                flash('El título y URL del video son obligatorios', 'warning')
                return redirect(request.url)
            
            # Actualizar en BD
            cur.execute("""
                UPDATE videos 
                SET titulo=%s, descripcion=%s, url_video=%s, categoria=%s
                WHERE id=%s
            """, (titulo, descripcion, url_video, categoria, id))
            conn.commit()
            
            flash('Video actualizado exitosamente', 'success')
            return redirect(url_for('modulo.admin_modulo'))
        
        # GET - Cargar datos
        cur.execute("SELECT * FROM videos WHERE id = %s", (id,))
        video = cur.fetchone()
        
        if not video:
            flash('Video no encontrado', 'warning')
            return redirect(url_for('modulo.admin_modulo'))
        
        return render_template('admin/modulo/editar_video.html', video=video)
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('modulo.admin_modulo'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@modulo_bp.route('/admin/eliminar-video/<int:id>', methods=['POST'])
def eliminar_video(id):
    """Eliminar video educativo"""
    if 'admin_id' not in session:
        return redirect(url_for('admin.login'))
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM videos WHERE id = %s", (id,))
        conn.commit()
        flash('Video eliminado exitosamente', 'success')
    except Exception as e:
        flash(f'Error al eliminar video: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()
    
    return redirect(url_for('modulo.admin_modulo'))