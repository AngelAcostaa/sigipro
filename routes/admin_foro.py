from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session
from .database import get_db_connection
from .forms import TemaForoForm
from datetime import datetime, timezone

admin_foro_bp = Blueprint('admin_foro', __name__, url_prefix='/admin/foro')

def es_admin():
    """Devuelve True si el usuario tiene permisos de administrador."""
    # Acepta True, 'True', 'true', 1, '1'
    val = session.get('admin_id')
    if val in (True, 'True', 'true', 1, '1'):
        return True

    # Fallback: si hay user_id, comprobar en la base de datos el rol actualizado
    admin_id = session.get('admin_id')
    if not admin_id:
        return False

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT admin FROM usuario WHERE id = %s", (admin_id))
        row = cur.fetchone()
        if not row:
            return False
        admin = row.get('admin') if isinstance(row, dict) else row[0]
        return str(admin).lower() in ('1',1)
    except Exception:
        return False
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()


@admin_foro_bp.route('/lista', methods=['GET'])
def lista_temas_admin():
    if not es_admin():
        flash('Acceso denegado. Requiere privilegios de administrador.', 'danger')
        return redirect(url_for('admin.index'))

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT t.*, u.nombre as autor_nombre,
                   (SELECT COUNT(*) FROM respuestas_foro WHERE tema_id = t.id) as num_respuestas
            FROM temas_foro t
            JOIN usuario u ON t.autor_id = u.id
            ORDER BY t.fecha_creacion DESC
        """)
        temas = cur.fetchall()
    except Exception as e:
        flash(f'Error al obtener los temas: {str(e)}', 'danger')
        temas = []
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

    return render_template('admin/foro/lista_foro.html', temas=temas)

@admin_foro_bp.route('/editar/<int:tema_id>', methods=['GET', 'POST'])
def editar_tema_admin(tema_id):
    if not es_admin():
        flash('Acceso denegado. Requiere privilegios de administrador.', 'danger')
        return redirect(url_for('admin.index'))

    form = TemaForoForm()
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # obtener tema existente
        cur.execute("""
            SELECT t.*, u.nombre as autor_nombre
            FROM temas_foro t
            JOIN usuario u ON t.autor_id = u.id
            WHERE t.id = %s
        """, (tema_id,))
        tema = cur.fetchone()
        if not tema:
            abort(404)

        if request.method == 'GET':
            form.titulo.data = tema['titulo']
            form.contenido.data = tema['contenido']
            form.estado.data = tema['estado']

        if form.validate_on_submit():
            now = datetime.now(timezone.utc)
            cur.execute("""
                UPDATE temas_foro
                SET titulo = %s, contenido = %s, fecha_modificacion = %s, estado = %s
                WHERE id = %s
            """, (form.titulo.data, form.contenido.data, now, form.estado.data if session.get('user_admin') else tema.get('estado'), tema_id))
            conn.commit()
            flash('Tema actualizado correctamente.', 'success')
            return redirect(url_for('admin_foro.lista_temas_admin'))

        return render_template('admin/foro/editar_foro.html', form=form, tema=tema)
    except Exception as e:
        flash(f'Error al editar el tema: {str(e)}', 'danger')
        return redirect(url_for('admin_foro.lista_temas_admin'))
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

@admin_foro_bp.route('/eliminar/<int:tema_id>', methods=['POST'])
def eliminar_tema_admin(tema_id):
    if not es_admin():
        flash('Acceso denegado. Requiere privilegios de administrador.', 'danger')
        return redirect(url_for('admin.index'))

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # opcional: eliminar respuestas relacionadas primero para mantener integridad
        cur.execute("DELETE FROM respuestas_foro WHERE tema_id = %s", (tema_id,))
        cur.execute("DELETE FROM temas_foro WHERE id = %s", (tema_id,))
        conn.commit()
        flash('Tema y sus respuestas eliminados.', 'success')
    except Exception as e:
        flash(f'Error al eliminar el tema: {str(e)}', 'danger')
    finally:
        if 'conn' in locals():
            cur.close()
            conn.close()

    return redirect(url_for('admin_foro.lista_temas_admin'))
