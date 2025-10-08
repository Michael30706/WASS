from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
import json
from scan import run_scan  # Assume this is your wrapped main() scan function

app = Flask(__name__)
app.secret_key = 'your_secret_key'


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/scan', methods=['POST'])
def scan():
    # Run the scan

    target_url = request.form.get('target_url')
    report_filename = run_scan(target_url)

    # Store the report filename in session to access it on the results page
    session['report_file'] = report_filename
    return redirect(url_for('results'))


@app.route('/results')
def results():
    report_file = session.get('report_file', None)
    report_data = {}

    if report_file:
        with open(report_file, 'r') as file:
            report_data = json.load(file)

    return render_template('results.html', report=report_data)


if __name__ == '__main__':
    app.run(debug=True)
