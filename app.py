import os, sqlite3
from functools import wraps
from flask import Flask, g, render_template, request, redirect, url_for, flash, session, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE=os.path.dirname(os.path.abspath(__file__))
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','dev-only-change-this-secret')
app.config['DATABASE']=os.path.join(BASE,'placement.db')
SCHEMA='''
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,full_name TEXT NOT NULL,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'admin');
CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY,enrollment TEXT UNIQUE NOT NULL,name TEXT NOT NULL,email TEXT NOT NULL,department TEXT NOT NULL,phone TEXT DEFAULT '',course TEXT DEFAULT '',year INTEGER DEFAULT 0,cgpa REAL DEFAULT 0,skills TEXT DEFAULT '',status TEXT DEFAULT 'Active');
CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY,name TEXT NOT NULL,industry TEXT DEFAULT '',location TEXT DEFAULT '',website TEXT DEFAULT '',email TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS drives(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL REFERENCES companies(id),role TEXT NOT NULL,package REAL DEFAULT 0,min_cgpa REAL DEFAULT 0,deadline TEXT DEFAULT '',drive_date TEXT DEFAULT '',description TEXT DEFAULT '',status TEXT DEFAULT 'Open');
CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),drive_id INTEGER NOT NULL REFERENCES drives(id),applied_at TEXT DEFAULT CURRENT_TIMESTAMP,status TEXT DEFAULT 'Applied',UNIQUE(student_id,drive_id));
CREATE TABLE IF NOT EXISTS interviews(id INTEGER PRIMARY KEY,application_id INTEGER NOT NULL REFERENCES applications(id),scheduled_at TEXT NOT NULL,round TEXT DEFAULT 'Technical',mode TEXT DEFAULT 'Online',details TEXT DEFAULT '');
'''
def db():
 if 'db' not in g:
  g.db=sqlite3.connect(app.config['DATABASE']); g.db.row_factory=sqlite3.Row; g.db.execute('PRAGMA foreign_keys=ON')
 return g.db
@app.teardown_appcontext
def close_db(e=None):
 c=g.pop('db',None)
 if c: c.close()
def init_db():
 c=sqlite3.connect(app.config['DATABASE']); c.executescript(SCHEMA); c.commit(); c.close()
def login_required(fn):
 @wraps(fn)
 def w(*a,**k):
  if not session.get('uid'): return redirect(url_for('login'))
  return fn(*a,**k)
 return w
def staff_only(fn):
 @wraps(fn)
 @login_required
 def w(*a,**k):
  if session.get('role') not in ('admin','staff'): flash('Staff access required.','error'); return redirect(url_for('dashboard'))
  return fn(*a,**k)
 return w
@app.context_processor
def context(): return {'me':session.get('name'),'role':session.get('role')}
@app.route('/')
def home(): return redirect(url_for('dashboard') if session.get('uid') else url_for('login'))
@app.route('/setup',methods=['GET','POST'])
def setup():
 if db().execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]: flash('Setup already completed. Please sign in.','info'); return redirect(url_for('login'))
 if request.method=='POST':
  f=request.form
  if not f.get('name','').strip() or not f.get('username','').strip() or len(f.get('password',''))<8: flash('Enter all details and use a password of at least 8 characters.','error')
  else:
   db().execute('INSERT INTO users(full_name,username,password_hash,role) VALUES(?,?,?,?)',(f['name'].strip(),f['username'].strip(),generate_password_hash(f['password']),'admin')); db().commit(); flash('Administrator created. Sign in now.','success'); return redirect(url_for('login'))
 return render_template('auth.html',setup=True)
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=db().execute('SELECT * FROM users WHERE username=?',(request.form.get('username','').strip(),)).fetchone()
  if u and check_password_hash(u['password_hash'],request.form.get('password','')):
   session.clear(); session.update(uid=u['id'],name=u['full_name'],role=u['role']); return redirect(url_for('dashboard'))
  flash('Incorrect username or password.','error')
 return render_template('auth.html',setup=False)
@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.route('/dashboard')
@login_required
def dashboard():
 d=db(); stats=[d.execute('SELECT COUNT(*) FROM students WHERE status="Active"').fetchone()[0],d.execute('SELECT COUNT(*) FROM companies').fetchone()[0],d.execute('SELECT COUNT(*) FROM drives WHERE status="Open"').fetchone()[0],d.execute('SELECT COUNT(*) FROM applications WHERE status="Selected"').fetchone()[0]]
 recent=d.execute('SELECT a.status,s.name student,c.name company,v.role FROM applications a JOIN students s ON s.id=a.student_id JOIN drives v ON v.id=a.drive_id JOIN companies c ON c.id=v.company_id ORDER BY a.id DESC LIMIT 8').fetchall()
 return render_template('dashboard.html',stats=stats,recent=recent)
@app.route('/students')
@staff_only
def students(): return render_template('students.html',rows=db().execute('SELECT * FROM students ORDER BY name').fetchall())
@app.route('/students/add',methods=['POST'])
@staff_only
def student_add():
 f=request.form
 try:
  db().execute('INSERT INTO students(enrollment,name,email,department,phone,course,year,cgpa,skills) VALUES(?,?,?,?,?,?,?,?,?)',(f['enrollment'].strip(),f['name'].strip(),f['email'].strip(),f['department'].strip(),f.get('phone',''),f.get('course',''),int(f.get('year') or 0),float(f.get('cgpa') or 0),f.get('skills',''))); db().commit(); flash('Student added.','success')
 except (sqlite3.IntegrityError,ValueError,KeyError): flash('Could not add student. Check required fields and enrollment number.','error')
 return redirect(url_for('students'))
@app.route('/students/<int:i>/delete',methods=['POST'])
@staff_only
def student_delete(i):
 try: db().execute('DELETE FROM students WHERE id=?',(i,)); db().commit(); flash('Student deleted.','success')
 except sqlite3.IntegrityError: flash('Student has applications and cannot be deleted.','error')
 return redirect(url_for('students'))
@app.route('/companies',methods=['GET','POST'])
@staff_only
def companies():
 if request.method=='POST':
  f=request.form
  if f.get('name','').strip(): db().execute('INSERT INTO companies(name,industry,location,website,email) VALUES(?,?,?,?,?)',(f['name'].strip(),f.get('industry',''),f.get('location',''),f.get('website',''),f.get('email',''))); db().commit(); flash('Company added.','success')
 return render_template('companies.html',rows=db().execute('SELECT * FROM companies ORDER BY name').fetchall())
@app.route('/drives')
@login_required
def drives(): return render_template('drives.html',rows=db().execute('SELECT v.*,c.name company FROM drives v JOIN companies c ON c.id=v.company_id ORDER BY v.id DESC').fetchall(),companies=db().execute('SELECT id,name FROM companies ORDER BY name').fetchall())
@app.route('/drives/add',methods=['POST'])
@staff_only
def drive_add():
 f=request.form
 try: db().execute('INSERT INTO drives(company_id,role,package,min_cgpa,deadline,drive_date,description) VALUES(?,?,?,?,?,?,?)',(int(f['company_id']),f['role'].strip(),float(f.get('package') or 0),float(f.get('min_cgpa') or 0),f.get('deadline',''),f.get('drive_date',''),f.get('description',''))); db().commit(); flash('Placement drive published.','success')
 except (ValueError,KeyError): flash('Select a company and enter a role.','error')
 return redirect(url_for('drives'))
@app.route('/drives/<int:i>/apply',methods=['POST'])
@staff_only
def apply(i):
 f=request.form
 try: db().execute('INSERT INTO applications(student_id,drive_id) VALUES(?,?)',(int(f['student_id']),i)); db().commit(); flash('Application recorded.','success')
 except (sqlite3.IntegrityError,ValueError): flash('Application already exists or selected records are invalid.','error')
 return redirect(url_for('applications'))
@app.route('/applications')
@login_required
def applications():
 rows=db().execute('SELECT a.*,s.name student,s.enrollment,c.name company,v.role FROM applications a JOIN students s ON s.id=a.student_id JOIN drives v ON v.id=a.drive_id JOIN companies c ON c.id=v.company_id ORDER BY a.id DESC').fetchall()
 students=db().execute('SELECT id,name,enrollment FROM students WHERE status="Active" ORDER BY name').fetchall(); drives=db().execute('SELECT id,role FROM drives WHERE status="Open"').fetchall()
 return render_template('applications.html',rows=rows,students=students,drives=drives)
@app.route('/applications/<int:i>/status',methods=['POST'])
@staff_only
def app_status(i):
 status=request.form.get('status')
 if status in ('Applied','Shortlisted','Interview','Selected','Rejected'): db().execute('UPDATE applications SET status=? WHERE id=?',(status,i)); db().commit(); flash('Status updated.','success')
 return redirect(url_for('applications'))
@app.route('/interviews',methods=['GET','POST'])
@staff_only
def interviews():
 if request.method=='POST':
  f=request.form
  try: db().execute('INSERT INTO interviews(application_id,scheduled_at,round,mode,details) VALUES(?,?,?,?,?)',(int(f['application_id']),f['scheduled_at'],f.get('round','Technical'),f.get('mode','Online'),f.get('details',''))); db().commit(); flash('Interview scheduled.','success')
  except (ValueError,KeyError): flash('Please select an application and date.','error')
 rows=db().execute('SELECT i.*,s.name student,c.name company,v.role FROM interviews i JOIN applications a ON a.id=i.application_id JOIN students s ON s.id=a.student_id JOIN drives v ON v.id=a.drive_id JOIN companies c ON c.id=v.company_id ORDER BY i.scheduled_at').fetchall()
 apps=db().execute('SELECT a.id,s.name student,c.name company,v.role FROM applications a JOIN students s ON s.id=a.student_id JOIN drives v ON v.id=a.drive_id JOIN companies c ON c.id=v.company_id').fetchall()
 return render_template('interviews.html',rows=rows,apps=apps)
@app.route('/reports')
@staff_only
def reports():
 d=db(); totals=[d.execute('SELECT COUNT(*) FROM students').fetchone()[0],d.execute('SELECT COUNT(*) FROM applications').fetchone()[0],d.execute("SELECT COUNT(*) FROM applications WHERE status='Selected'").fetchone()[0],d.execute('SELECT COUNT(*) FROM companies').fetchone()[0]]
 depts=d.execute('SELECT department,COUNT(*) total FROM students GROUP BY department ORDER BY total DESC').fetchall(); return render_template('reports.html',totals=totals,depts=depts)
@app.route('/reports/export.csv')
@staff_only
def export():
 rows=db().execute('SELECT s.enrollment,s.name,s.department,c.name,v.role,v.package,a.status,a.applied_at FROM applications a JOIN students s ON s.id=a.student_id JOIN drives v ON v.id=a.drive_id JOIN companies c ON c.id=v.company_id').fetchall()
 def q(x): return '"'+str(x or '').replace('"','""')+'"'
 data=['Enrollment,Student,Department,Company,Position,Package LPA,Status,Applied At']+[','.join(q(x) for x in r) for r in rows]
 return Response('\n'.join(data),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=placement-report.csv'})
if __name__=='__main__':
 init_db(); app.run(host='127.0.0.1',port=5000,debug=False)
