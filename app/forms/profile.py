from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import Length, Optional
class ProfileForm(FlaskForm):
    """Server-side validated profile data form for upcoming CRUD screens."""
    full_name = StringField('Nombre', validators=[Optional(), Length(max=160)])
    headline = StringField('Presentación', validators=[Optional(), Length(max=180)])
    introduction = TextAreaField('Introducción', validators=[Optional(), Length(max=5000)])
    about = TextAreaField('Acerca de mí', validators=[Optional(), Length(max=10000)])
    location = StringField('Ubicación', validators=[Optional(), Length(max=160)])
    submit = SubmitField('Guardar')
