from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'queue.db')

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'change-this-in-production'

db = SQLAlchemy(app)

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    token = db.Column(db.Integer, nullable=False, index=True)
    status = db.Column(db.String(20), default='waiting')  # waiting, served
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Customer {self.token} - {self.name} ({self.status})>"

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    waiting = Customer.query.filter_by(status='waiting').order_by(Customer.token).all()
    served = Customer.query.filter_by(status='served').order_by(Customer.token.desc()).limit(10).all()
    next_token = db.session.query(db.func.max(Customer.token)).scalar() or 0
    return render_template('index.html', waiting=waiting, served=served, next_token=next_token+1)

@app.route('/add', methods=['GET','POST'])
def add():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        if not name:
            flash('Name is required', 'danger')
            return redirect(url_for('add'))
        last = db.session.query(db.func.max(Customer.token)).scalar() or 0
        token = last + 1
        c = Customer(name=name, token=token)
        db.session.add(c)
        db.session.commit()
        flash(f'Added {name} with token {token}', 'success')
        return redirect(url_for('index'))
    return render_template('add.html')

@app.route('/serve', methods=['POST'])
def serve():
    # get earliest waiting
    next_customer = Customer.query.filter_by(status='waiting').order_by(Customer.token).first()
    if not next_customer:
        flash('No one in queue', 'info')
    else:
        next_customer.status = 'served'
        db.session.commit()
        flash(f'Served token {next_customer.token} - {next_customer.name}', 'success')
    return redirect(url_for('index'))

@app.route('/reset', methods=['POST'])
def reset():
    # careful: deletes all records
    Customer.query.delete()
    db.session.commit()
    flash('Queue cleared', 'warning')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)