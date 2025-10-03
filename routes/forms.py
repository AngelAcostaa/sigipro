from flask_wtf import FlaskForm
from wtforms import StringField, FileField, SubmitField, PasswordField, EmailField, TextAreaField, SelectField, DateTimeField, BooleanField, MultipleFileField
from wtforms.validators import DataRequired, Email, EqualTo, Length
from flask_wtf.file import FileField, FileAllowed


class ContactoForm(FlaskForm):
    nombre = StringField('Nombre', validators=[DataRequired(message='El nombre es obligatorio')])
    email = EmailField('Email', validators=[
        DataRequired(message='El correo es obligatorio'),
        Email(message='Ingresa un correo válido')
    ])
    asunto = StringField('Asunto', validators=[DataRequired(message='El asunto es obligatorio')])
    mensaje = TextAreaField('Mensaje', validators=[DataRequired(message='El mensaje es obligatorio')])
    submit = SubmitField('Enviar')




class RegistroForm(FlaskForm):
    """Formulario para registro de nuevos usuarios con validación y protección CSRF."""
    nombre = StringField('Nombre completo', validators=[DataRequired(message='El nombre es obligatorio')])
    correo = EmailField('Correo electrónico', validators=[
        DataRequired(message='El correo es obligatorio'),
        Email(message='Ingresa un correo válido')
    ])
    contraseña = PasswordField('Contraseña', validators=[DataRequired(message='La contraseña es obligatoria')])
    confirmar_contraseña = PasswordField('Confirmar contraseña', validators=[
        DataRequired(message='Confirma tu contraseña'),
        EqualTo('contraseña', message='Las contraseñas deben coincidir')
    ])
    imagen = FileField('Imagen de perfil (opcional)')
    submit = SubmitField('Registrarse')

class PerfilForm(FlaskForm):
    """Formulario para editar perfil de usuario"""
    nombre_completo = StringField('Nombre Completo', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    telefono = StringField('Teléfono')
    direccion = StringField('Dirección')
    biografia = TextAreaField('Biografía')
    foto_perfil = FileField('Foto de Perfil', validators=[FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Solo imágenes!')])    
    submit = SubmitField('Guardar Cambios')




class TemaForoForm(FlaskForm):
    """Formulario para crear un nuevo tema en el foro."""
    titulo = StringField('Título', validators=[DataRequired(message='El título es obligatorio'), Length(max=100)])
    contenido = TextAreaField('Contenido', validators=[DataRequired(message='El contenido es obligatorio'), Length(max=1000)])
    estado = SelectField('Estado', choices=[('abierto','Abierto'),('cerrado','Cerrado'),('pendiente','Pendiente'),('resuelto','Resuelto')], default='abierto')
    submit = SubmitField('Crear Tema')



class RespuestaForoForm(FlaskForm):
    """Formulario para responder a un tema en el foro."""
    contenido = TextAreaField('Respuesta', validators=[DataRequired(message='La respuesta no puede estar vacía'), Length(max=1000)])
    submit = SubmitField('Responder')


class NoticiaForm(FlaskForm):
    titulo = StringField('Título', validators=[DataRequired()])
    categoria = SelectField('Categoría', choices=[('eventos','Eventos'),('proyectos','Proyectos'),('comunidad','Comunidad'),('cultural','Cultural')])
    contenido = TextAreaField('Contenido', validators=[DataRequired()])
    imagen = FileField('Imagen Principal', validators=[FileAllowed(['jpg','jpeg','png'],'Solo imágenes')])
    galeria = MultipleFileField('Galería', validators=[FileAllowed(['jpg','jpeg','png'],'Solo imágenes')])
    archivos_adjuntos = MultipleFileField('Archivos Adjuntos')
    fecha_publicacion = DateTimeField('Fecha de publicación', format='%Y-%m-%dT%H:%M')
    publicar = BooleanField('Publicar')
    submit = SubmitField('Guardar')
