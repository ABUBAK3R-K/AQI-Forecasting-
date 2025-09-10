from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, SelectField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, ValidationError
from werkzeug.security import generate_password_hash

from . import db
from .models import User

bp = Blueprint('auth', __name__)


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class RegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired()])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=32)])
    age = IntegerField('Age', validators=[Optional(), NumberRange(min=1, max=120)])
    health_condition = SelectField('Health Condition', 
                                 choices=[('', 'None'), ('asthma', 'Asthma'), 
                                        ('copd', 'COPD'), ('heart', 'Heart Disease'),
                                        ('diabetes', 'Diabetes'), ('other', 'Other')],
                                 validators=[Optional()])
    language = SelectField('Preferred Language',
                          choices=[('en', 'English'), ('es', 'Spanish'), 
                                 ('fr', 'French'), ('de', 'German'),
                                 ('it', 'Italian'), ('pt', 'Portuguese'),
                                 ('zh', 'Chinese'), ('ja', 'Japanese'),
                                 ('ko', 'Korean'), ('ar', 'Arabic'),
                                 ('hi', 'Hindi'), ('ru', 'Russian')],
                          default='en')
    submit = SubmitField('Register')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different email.')

    def validate_confirm_password(self, confirm_password):
        if self.password.data != confirm_password.data:
            raise ValidationError('Passwords must match.')


class ProfileUpdateForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=32)])
    age = IntegerField('Age', validators=[Optional(), NumberRange(min=1, max=120)])
    health_condition = SelectField('Health Condition', 
                                 choices=[('', 'None'), ('asthma', 'Asthma'), 
                                        ('copd', 'COPD'), ('heart', 'Heart Disease'),
                                        ('diabetes', 'Diabetes'), ('other', 'Other')],
                                 validators=[Optional()])
    language = SelectField('Preferred Language',
                          choices=[('en', 'English'), ('es', 'Spanish'), 
                                 ('fr', 'French'), ('de', 'German'),
                                 ('it', 'Italian'), ('pt', 'Portuguese'),
                                 ('zh', 'Chinese'), ('ja', 'Japanese'),
                                 ('ko', 'Korean'), ('ar', 'Arabic'),
                                 ('hi', 'Hindi'), ('ru', 'Russian')])
    submit = SubmitField('Update Profile')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('main.dashboard')
            return redirect(next_page)
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('auth/login.html', form=form)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data,
            age=form.age.data,
            health_condition=form.health_condition.data,
            language=form.language.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileUpdateForm(obj=current_user)
    
    if form.validate_on_submit():
        current_user.name = form.name.data
        current_user.phone = form.phone.data
        current_user.age = form.age.data
        current_user.health_condition = form.health_condition.data
        current_user.language = form.language.data
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html', form=form)


# API endpoints for AJAX requests
@bp.route('/api/check-email', methods=['POST'])
def check_email():
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({'available': False, 'error': 'Email is required'})
    
    user = User.query.filter_by(email=email).first()
    return jsonify({'available': user is None})
