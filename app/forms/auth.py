from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length
class LoginForm(FlaskForm):
    username = StringField('Usuario', validators=[DataRequired(), Length(max=80)])
    password = PasswordField('Contraseña', validators=[DataRequired(), Length(max=256)])
    submit = SubmitField('Ingresar')
