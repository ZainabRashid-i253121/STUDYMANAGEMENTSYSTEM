from flask import Flask, render_template

# Point to the templates folder (which A created at root)
app = Flask(__name__, template_folder='templates', static_folder='UI/static')
app.secret_key = 'dev-key-change-in-production'

@app.route('/')
@app.route('/dashboard')
def dashboard():
    return render_template('base.html', page_title="Dashboard")

@app.route('/tasks')
def tasks():
    return render_template('base.html', page_title="Tasks & Deadlines")

@app.route('/schedule')
def schedule():
    return render_template('base.html', page_title="Study Schedule")

@app.route('/availability')
def availability():
    return render_template('base.html', page_title="Manage Availability")

@app.route('/reminders')
def reminders():
    return render_template('base.html', page_title="Reminders")

@app.route('/timer')
def timer():
    return render_template('base.html', page_title="Study Timer")

@app.route('/login')
def login():
    return render_template('login.html')

if __name__ == '__main__':
    app.run(debug=True)