from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app.auth.forms import LoginForm

auth_bp = Blueprint('auth', __name__, template_folder='../templates')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin.prices_page'))
        return redirect(url_for('quote.quote_page'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password.', 'danger')
            return render_template('login.html', form=form)

        if not user.is_active:
            flash('This account has been disabled.', 'danger')
            return render_template('login.html', form=form)

        login_user(user)
        next_page = request.args.get('next')
        if next_page:
            return redirect(next_page)
        if user.is_admin():
            return redirect(url_for('admin.prices_page'))
        return redirect(url_for('quote.quote_page'))

    return render_template('login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
