from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session
from datetime import datetime, timezone, timedelta
from .database import get_db_connection
from .forms import TemaForoForm, RespuestaForoForm
import traceback
from zoneinfo import ZoneInfo

foro_bp = Blueprint('foro', __name__, url_prefix='/foro')

try:
    from zoneinfo import ZoneInfo
    ZONE_BOGOTA = ZoneInfo('America/Bogota')
except Exception:
    ZONE_BOGOTA = timezone(timedelta(hours=-5))

def to_bogota(dt):
    if not dt:
        return None
    # parsear si viene como string
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except Exception:
            try:
                dt = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S')
            except Exception:
                return None
    # si naive, asumir que está en UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZONE_BOGOTA)

def usuario_actual():
    """Devuelve el id y nombre del usuario logueado, o None si no hay sesión."""
    if 'user_id' in session and 'usuario' in session:
        return {'id': session['user_id'], 'nombre': session['usuario']}
    return None

@foro_bp.route('/', methods=['GET', 'POST'])
def foro():
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión para acceder al foro.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))

    form = TemaForoForm()

    if form.validate_on_submit():
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            estado_tema = form.estado.data if session.get('user_admin') else 'abierto'
            now_utc = datetime.now(timezone.utc)
            cur.execute("""
                INSERT INTO temas_foro (titulo, contenido, autor_id, estado, fecha_creacion)
                VALUES (%s, %s, %s, %s, %s)
            """, (form.titulo.data, form.contenido.data, user['id'], estado_tema, now_utc))
            conn.commit()
            flash('¡Tema creado exitosamente!', 'success')
            return redirect(url_for('foro.foro'))
        except Exception as e:
            traceback.print_exc()
            flash(f'Error al crear el tema: {str(e)}', 'danger')
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT t.id, t.titulo, t.contenido, t.autor_id, t.fecha_creacion, t.estado, t.fecha_modificacion,
                u.nombre as autor_nombre,
                (SELECT COUNT(*) FROM respuestas_foro WHERE tema_id = t.id) as num_respuestas
            FROM temas_foro t
            JOIN usuario u ON t.autor_id = u.id
            ORDER BY t.fecha_creacion DESC
        """)
        temas = cur.fetchall()
        
        for t in temas:
            t['fecha_creacion'] = to_bogota(t.get('fecha_creacion'))
            t['fecha_modificacion'] = to_bogota(t.get('fecha_modificacion'))

    except Exception as e:
        flash(f'Error al cargar los temas: {str(e)}', 'danger')
        temas = []
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

    return render_template('institucional/foro.html', form=form, temas=temas)

@foro_bp.route('/tema/<int:tema_id>', methods=['GET', 'POST'])
def ver_tema(tema_id):
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión para responder en el foro.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT t.id, t.titulo, t.contenido, t.autor_id, t.fecha_creacion, t.estado, t.fecha_modificacion,
                u.nombre as autor_nombre
            FROM temas_foro t
            JOIN usuario u ON t.autor_id = u.id
            WHERE t.id = %s
        """, (tema_id,))
        tema = cur.fetchone()
        
        if not tema:
            abort(404)
            
        tema['fecha_creacion'] = to_bogota(tema.get('fecha_creacion'))
        tema['fecha_modificacion'] = to_bogota(tema.get('fecha_modificacion'))

        # Parche: si fecha_modificacion es igual a fecha_creacion, ocultarla
        if tema.get('fecha_modificacion') and tema.get('fecha_creacion'):
            # Comparar solo hasta segundos
            fc = tema['fecha_creacion'].replace(microsecond=0)
            fm = tema['fecha_modificacion'].replace(microsecond=0)
            if fc == fm:
                tema['fecha_modificacion'] = None

        cur.execute("""
            SELECT r.*, u.nombre as autor_nombre
            FROM respuestas_foro r
            JOIN usuario u ON r.autor_id = u.id
            WHERE r.tema_id = %s
            ORDER BY r.fecha_respuesta ASC
        """, (tema_id,))
        respuestas = cur.fetchall()
        
        # Convertir fechas de respuestas a Bogotá
        for resp in respuestas:
            resp['fecha_respuesta'] = to_bogota(resp.get('fecha_respuesta'))
            resp['fecha_modificacion'] = to_bogota(resp.get('fecha_modificacion'))
            # Ocultar fecha_modificacion si es igual a fecha_respuesta
            if resp.get('fecha_modificacion') and resp.get('fecha_respuesta'):
                fr = resp['fecha_respuesta'].replace(microsecond=0)
                fm = resp['fecha_modificacion'].replace(microsecond=0)
                if fr == fm:
                    resp['fecha_modificacion'] = None
        
        tema['respuestas'] = respuestas

        form = RespuestaForoForm()
        if form.validate_on_submit():
            now_utc = datetime.now(timezone.utc)
            cur.execute("""
                INSERT INTO respuestas_foro (tema_id, contenido, autor_id, fecha_respuesta)
                VALUES (%s, %s, %s, %s)
            """, (tema_id, form.contenido.data, user['id'], now_utc))
            conn.commit()
            flash('¡Respuesta publicada!', 'success')
            return redirect(url_for('foro.ver_tema', tema_id=tema_id))

        return render_template('institucional/ver_tema.html', tema=tema, form=form)
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@foro_bp.route('/tema/<int:tema_id>/editar', methods=['GET','POST'])
def editar_tema(tema_id):
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM temas_foro WHERE id = %s", (tema_id,))
        tema = cur.fetchone()
        if not tema:
            abort(404)
        if tema['autor_id'] != user['id'] and not session.get('user_admin'):
            abort(403)

        form = TemaForoForm()
        if request.method == 'GET':
            form.titulo.data = tema['titulo']
            form.contenido.data = tema['contenido']
            form.estado.data = tema.get('estado','abierto')

        if form.validate_on_submit():
            now_utc = datetime.now(timezone.utc)
            estado_actualizado = form.estado.data if session.get('user_admin') else tema.get('estado')
            
            # CORRECCIÓN: Orden correcto de parámetros
            cur.execute("""
                UPDATE temas_foro
                SET titulo=%s, contenido=%s, fecha_modificacion=%s, estado=%s
                WHERE id=%s
            """, (form.titulo.data, form.contenido.data, now_utc, estado_actualizado, tema_id))
            conn.commit()
            flash('Tema actualizado exitosamente', 'success')
            return redirect(url_for('foro.ver_tema', tema_id=tema_id))

        return render_template('institucional/editar_tema.html', form=form, tema=tema)
    finally:
        cur.close()
        conn.close()

@foro_bp.route('/tema/<int:tema_id>/eliminar', methods=['POST'])
def eliminar_tema(tema_id):
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT autor_id FROM temas_foro WHERE id = %s", (tema_id,))
        row = cur.fetchone()
        if not row:
            abort(404)
        if row['autor_id'] != user['id'] and not session.get('user_admin'):
            abort(403)
        cur.execute("DELETE FROM respuestas_foro WHERE tema_id = %s", (tema_id,))
        cur.execute("DELETE FROM temas_foro WHERE id = %s", (tema_id,))
        conn.commit()
        flash('Tema eliminado exitosamente', 'success')
        return redirect(url_for('foro.foro'))
    finally:
        cur.close()
        conn.close()

@foro_bp.route('/tema/<int:tema_id>/respuesta/<int:respuesta_id>/editar', methods=['GET','POST'])
def editar_respuesta(tema_id, respuesta_id):
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM respuestas_foro WHERE id = %s", (respuesta_id,))
        resp = cur.fetchone()
        if not resp:
            abort(404)
        if resp['autor_id'] != user['id'] and not session.get('user_admin'):
            abort(403)
        form = RespuestaForoForm()
        if request.method == 'GET':
            form.contenido.data = resp['contenido']
        if form.validate_on_submit():
            now_utc = datetime.now(timezone.utc)
            cur.execute("""
                UPDATE respuestas_foro
                SET contenido=%s, fecha_modificacion=%s
                WHERE id=%s
            """, (form.contenido.data, now_utc, respuesta_id))
            conn.commit()
            flash('Respuesta actualizada exitosamente', 'success')
            return redirect(url_for('foro.ver_tema', tema_id=tema_id))
        return render_template('institucional/editar_respuesta.html', form=form, respuesta=resp, tema_id=tema_id)
    finally:
        cur.close()
        conn.close()

@foro_bp.route('/tema/<int:tema_id>/respuesta/<int:respuesta_id>/eliminar', methods=['POST'])
def eliminar_respuesta(tema_id, respuesta_id):
    user = usuario_actual()
    if not user:
        flash('Debes iniciar sesión.', 'warning')
        return redirect(url_for('auth.iniciar_sesion'))
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT autor_id FROM respuestas_foro WHERE id = %s", (respuesta_id,))
        row = cur.fetchone()
        if not row:
            abort(404)
        if row['autor_id'] != user['id'] and not session.get('user_admin'):
            abort(403)
        cur.execute("DELETE FROM respuestas_foro WHERE id = %s", (respuesta_id,))
        conn.commit()
        flash('Respuesta eliminada exitosamente', 'success')
        return redirect(url_for('foro.ver_tema', tema_id=tema_id))
    finally:
        cur.close()
        conn.close()