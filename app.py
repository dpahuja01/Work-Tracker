from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pytz

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///work_tracker.db'
db = SQLAlchemy(app)

def format_datetime_ist(value):
    utc_time = value.replace(tzinfo=pytz.utc)
    ist = utc_time.astimezone(pytz.timezone('Asia/Kolkata'))
    return ist.strftime('%Y-%m-%d %H:%M IST')

app.jinja_env.filters['datetime_ist'] = format_datetime_ist

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    team = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Pending')
    quadrant = db.Column(db.String(30), default='not-urgent-not-important')
    updates = db.relationship('TaskUpdate', backref='task', cascade='all, delete-orphan')

class TaskUpdate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('task.id'), nullable=False)
    remark = db.Column(db.String(200), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status_change = db.Column(db.String(20))

class Goal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200))
    due_date = db.Column(db.DateTime)
    progress = db.Column(db.Integer, default=0)

@app.route('/')
def index():
    teams = [team[0] for team in db.session.query(Task.team).distinct()]
    grouped_tasks = {team: Task.query.filter_by(team=team).order_by(Task.date.desc()).all()
                    for team in teams}
    # Add all tasks for matrix view
    grouped_tasks['All'] = Task.query.order_by(Task.date.desc()).all()
    return render_template('index.html', grouped_tasks=grouped_tasks)

@app.route('/goals')
def goals():
    goals = Goal.query.order_by(Goal.due_date).all()
    return render_template('goals.html', goals=goals)

@app.route('/add', methods=['POST'])
def add():
    if request.form.get('type') == 'task':
        new_task = Task(
            team=request.form['team'],
            description=request.form['description']
        )
        db.session.add(new_task)
    elif request.form.get('type') == 'goal':
        new_goal = Goal(
            title=request.form['title'],
            description=request.form['description'],
            due_date=datetime.strptime(request.form['due_date'], '%Y-%m-%d')
        )
        db.session.add(new_goal)

    db.session.commit()
    return redirect(url_for('goals' if request.args.get('type') == 'goal' else 'index'))

@app.route('/add_update/<int:task_id>', methods=['POST'])
def add_update(task_id):
    task = Task.query.get_or_404(task_id)
    new_update = TaskUpdate(
        task_id=task_id,
        remark=request.form['remark'],
        status_change=request.form.get('status_change')
    )
    db.session.add(new_update)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    task = Task.query.get_or_404(id)
    new_status = 'Completed' if task.status == 'Pending' else 'Pending'
    task.status = new_status

    # Create an automatic update for status change
    new_update = TaskUpdate(
        task_id=id,
        remark=f"Status changed to {new_status}",
        status_change=new_status
    )
    db.session.add(new_update)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/update_quadrant/<int:task_id>', methods=['POST'])
def update_quadrant(task_id):
    task = Task.query.get_or_404(task_id)
    data = request.get_json(silent=True) # Try to get JSON data silently
    if data and 'quadrant' in data:
        new_quadrant = data['quadrant']
        print(f"Updating task {task_id} from {task.quadrant} to {new_quadrant} (JSON)")  # Debug log
    else:
        # If JSON data is not available, try form data
        new_quadrant = request.form.get('quadrant')
        if new_quadrant:
            print(f"Updating task {task_id} from {task.quadrant} to {new_quadrant} (Form)")  # Debug log
        else:
            return 'Invalid request', 400

    task.quadrant = new_quadrant
    db.session.commit()
    return jsonify({'quadrant': new_quadrant})


@app.route('/delete/<int:id>')
def delete(id):
    if request.args.get('type') == 'task':
        task = Task.query.get_or_404(id)
        db.session.delete(task)
    elif request.args.get('type') == 'goal':
        goal = Goal.query.get_or_404(id)
        db.session.delete(goal)

    db.session.commit()
    return redirect(url_for('index'))

@app.cli.command("init-db")
def init_db():
    with app.app_context():
        db.drop_all()
        db.create_all()
    print("Database initialized successfully!")

if __name__ == '__main__':
    app.run(debug=True)
