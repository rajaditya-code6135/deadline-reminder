from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from apscheduler.schedulers.background import BackgroundScheduler
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///deadlines.db'
db = SQLAlchemy(app)

# Database model
class Deadline(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    email = db.Column(db.String(100), nullable=False)

# Create tables
with app.app_context():
    db.create_all()

# Email sender function
def send_email(to, subject, body):
    sender = "your@gmail.com"
    password = "your-app-password"  # Use Gmail app password
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender
    msg['To'] = to

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, to, msg.as_string())
            print(f"✅ Email sent to {to}")
    except Exception as e:
        print(f"❌ Error sending email: {e}")

# API route: Add deadline
@app.route('/api/deadlines', methods=['POST'])
def add_deadline():
    data = request.json
    deadline = Deadline(
        title=data['title'],
        due_date=datetime.fromisoformat(data['dueDate']),
        email=data['email']
    )
    db.session.add(deadline)
    db.session.commit()
    return jsonify({"message": "Deadline saved!", "deadline": {
        "title": deadline.title,
        "dueDate": deadline.due_date,
        "email": deadline.email
    }})

# API route: Get all deadlines
@app.route('/api/deadlines', methods=['GET'])
def get_deadlines():
    deadlines = Deadline.query.all()
    return jsonify([{
        "title": d.title,
        "dueDate": d.due_date.isoformat(),
        "email": d.email
    } for d in deadlines])

# Scheduler job: check deadlines
def check_deadlines():
    now = datetime.now()
    upcoming = now + timedelta(hours=1)
    tasks = Deadline.query.filter(Deadline.due_date.between(now, upcoming)).all()
    for task in tasks:
        send_email(task.email, "⏰ Deadline Reminder",
                   f'Reminder: "{task.title}" is due at {task.due_date}')

# Run scheduler
scheduler = BackgroundScheduler()
scheduler.add_job(func=check_deadlines, trigger="interval", minutes=30)
scheduler.start()

if __name__ == '__main__':
    app.run(port=5000, debug=True)