from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SelectField, PasswordField
from wtforms.validators import DataRequired, Length, Optional
from wtforms.widgets import TextArea

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class CategoryForm(FlaskForm):
    name_som = StringField('Somali name', validators=[DataRequired(), Length(max=50)], filters=[lambda value: value.strip() if value else value], render_kw={'maxlength': 50})
    name_eng = StringField('English name', validators=[DataRequired(), Length(max=50)], filters=[lambda value: value.strip() if value else value], render_kw={'maxlength': 50})

class StoryForm(FlaskForm):
    content_som = TextAreaField('Content (Somali)', validators=[DataRequired()], widget=TextArea())
    content_eng = TextAreaField('Content (English)', validators=[DataRequired()], widget=TextArea())
    submitter_name = StringField('Author name', validators=[Optional(), Length(max=30)], render_kw={'maxlength': 30})
    submitter_title = StringField('Author title (optional)', validators=[Optional(), Length(max=50)], render_kw={'maxlength': 50})
    author_image = FileField('Author profile picture (optional)', validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Images only!')])
    image = FileField('Cover Image', validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Images only!')])
    status = SelectField('Status', choices=[('draft', 'Draft'), ('published', 'Published')], validators=[DataRequired()])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
