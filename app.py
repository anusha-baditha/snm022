from flask  import Flask,request,render_template,redirect,url_for,flash,session,send_file,jsonify
from flask_session import Session
from otp import genotp
from cmail import send_mail
from stoken import endata,dndata
from mysql.connector import (connection)
from io import BytesIO
import  re
import flask_excel as excel
mydb=connection.MySQLConnection(user='flaskuser',host='localhost',password='password',db='flaskdb')
app=Flask(__name__)
excel.init_excel(app)
app.secret_key='code123'
app.config['SESSION_TYPE']='filesystem'
Session(app)
@app.route('/')
def home():
    return render_template('welcome.html')
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        username=request.form['uname']
        useremail=request.form['email']
        userpassword=request.form['password']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from userdata where useremail=%s',[useremail])
            email_count=cursor.fetchone() #(1,) or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not verify useremail')
            return redirect(url_for('register'))
        else:
            if email_count[0]==0:
                gotp=genotp()
                userdata={'username':username,'useremail':useremail,'userpassword':userpassword,'server_otp':gotp}
                subject='OTP for snm Apllication'
                body=f'use the given otp for snm app {gotp}'
                send_mail(to=useremail,body=body,subject=subject)
                flash('OTP has been sent to given mail')
                return redirect(url_for('otpverify',data_info=endata(userdata)))
            elif email_count[0]==1:
                flash('User already existed')
    return render_template('register.html')
@app.route('/otpverify/<data_info>',methods=['GET','POST'])
def otpverify(data_info):
    try:
        sdata=dndata(data_info)

    except Exception as e:
        print(e)
        flash('could not verify otp')
        return redirect(url_for('register'))
    else:
        if request.method=='POST':
            user_otp=request.form['otp']
            if sdata['server_otp']==user_otp:
                try:
                    cursor=mydb.cursor(buffered=True)
                    cursor.execute('insert into userdata(username,useremail,password) values(%s,%s,%s)',[sdata['username'],sdata['useremail'],sdata['userpassword']])
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('Could not store user details ')
                    return redirect(url_for('otpverify',data_info=data_info))
                else:
                    flash('Registration successfull')
                    return redirect(url_for('userlogin'))
            else:
                flash('Invalid otp')    
    return render_template('otp.html')
@app.route('/userlogin',methods=['GET','POST'])
def userlogin():
    if request.method=='POST':
        login_useremail=request.form['useremail']
        login_password=request.form['password']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from userdata where useremail=%s',[login_useremail])
            email_count=cursor.fetchone()[0] # (1,) Or (0,)
            if email_count==1:
                cursor.execute('select password from userdata where useremail=%s',[login_useremail])
                stored_password=cursor.fetchone()[0]
                if stored_password==login_password:
                    session['user']=login_useremail
                    return redirect(url_for('dashboard'))
                else:
                    flash('invalid password')
                    return redirect(url_for('userlogin'))
            elif email_count==0:
                flash('No email found pls register now')
                return redirect(url_for('register'))
            else:
                flash('Invalid emailid')
                return redirect(url_for('userlogin'))
        except Exception as e:
            print(e)
            flash('Could not verify login details')
            return redirect(url_for('userlogin'))            
    return render_template('userlogin.html')
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
    if  not session.get('user'):
        flash('pls login to add a notes')
        return redirect(url_for('userlogin'))
    if request.method=='POST':
        notes_title=request.form['title']
        notes_content=request.form['content']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()[0] #(1,)
            cursor.execute('insert into notedata(notes_title,notes_content,user_id) values(%s,%s,%s)',[notes_title,notes_content,user_id])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not store notesdetails')
            return redirect(url_for('addnotes'))
        else:
            flash('notes added successfully')
            return redirect(url_for('addnotes'))

    return render_template('addnotes.html')
@app.route('/viewallnotes')
def viewallnotes():
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select notesid,notes_title,created_at from notedata where user_id=%s',[user_id]) #[(1,'anc','2026-02-23 2:56:2'),]
        notesdata=cursor.fetchall()
        print(notesdata)
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch notesdetails')
        return redirect(url_for('dashboard'))
    else:
        return render_template('viewallnotes.html',notesdata=notesdata)
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select notesid,notes_title,notes_content,created_at from notedata where user_id=%s and notesid=%s',[user_id,nid]) #[(1,'anc','2026-02-23 2:56:2'),]
        notesdata=cursor.fetchone() #(1,'python','programming','2026-24')
        print(notesdata)
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch notesdetails')
        return redirect(url_for('dashboard'))
    else:
        return render_template('viewnotes.html',notesdata=notesdata)  
@app.route('/deletenotes/<nid>')
def deletenotes(nid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('delete from notedata where user_id=%s and notesid=%s',[user_id,nid]) 
        mydb.commit()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not delete notesdetails')
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('viewallnotes')) 
@app.route('/updatenotes/<nid>',methods=['GET','POST'])
def updatenotes(nid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select notesid,notes_title,notes_content,created_at from notedata where user_id=%s and notesid=%s',[user_id,nid]) #[(1,'anc','2026-02-23 2:56:2'),]
        notesdata=cursor.fetchone() #(1,'python','programming','2026-24')
        print(notesdata)
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch notesdetails')
        return redirect(url_for('dashboard'))
    else:
        if request.method=='POST':
            updated_title=request.form['title'] 
            updated_content=request.form['content']
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()[0] #(1,)
                cursor.execute('update notedata set notes_title=%s,notes_content=%s where notesid=%s and user_id=%s ',[updated_title,updated_content,nid,user_id])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('could not update notesdetails')
                return redirect(url_for('viewallnotes'))
            else:
                return redirect(url_for('updatenotes',nid=nid))
        return render_template('updatenotes.html',notesdata=notesdata)  
@app.route('/uploadfile',methods=['GET','POST'])
def uploadfile():
    if session.get('user'):
        if request.method=='POST':
            filedata=request.files['file']
            fname=filedata.filename
            f_data=filedata.read()
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()[0] #(1,)
                cursor.execute('insert into filedata(filename,filedata,user_id) values(%s,%s,%s)',[fname,f_data,user_id])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Could not store file data')
                return redirect(url_for('uploadfile'))
            else:
                flash('file uploaded successfully')
                return redirect(url_for('uploadfile'))

        return render_template('uploadfile.html') 
    else:
        flash('pls login to upload file')
        return redirect(url_for('userlogin'))
@app.route('/viewallfiles')
def viewallfiles():
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select fid,filename,created_at from filedata where user_id=%s',[user_id]) #[(1,'anc','2026-02-23 2:56:2'),]
        allfilesdata=cursor.fetchall()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch filesdetails')
        return redirect(url_for('dashboard'))
    else:
        return render_template('viewallfiles.html',filesdata=allfilesdata)
@app.route('/viewfile/<fid>')
def viewfile(fid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select fid,filename,filedata,created_at from filedata where user_id=%s and fid=%s',[user_id,fid]) #(1,'anc','sdfghjkbnj','2026-02-23 2:56:2'),
        file_data=cursor.fetchone()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch filesdetails')
        return redirect(url_for('viewallfiles'))
    else:
        bytesdata=BytesIO(file_data[2])
        return send_file(bytesdata,as_attachment=False,download_name=file_data[1])
@app.route('/downloadfile/<fid>')
def downloadfile(fid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select fid,filename,filedata,created_at from filedata where user_id=%s and fid=%s',[user_id,fid]) #(1,'anc','sdfghjkbnj','2026-02-23 2:56:2'),
        file_data=cursor.fetchone()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch filesdetails')
        return redirect(url_for('viewallfiles'))
    else:
        bytesdata=BytesIO(file_data[2])
        return send_file(bytesdata,as_attachment=True,download_name=file_data[1])
@app.route('/deletefile/<fid>')
def deletefile(fid):
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('delete from filedata where user_id=%s and fid=%s',[user_id,fid]) 
        mydb.commit()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not delete filesdetails')
        return redirect(url_for('viewallfiles'))
    else:
        flash('file deleted successfully')
        return redirect(url_for('viewallfiles'))
@app.route('/getexceldata')
def getexceldata():
    if not session.get('user'):
        flash('pls login to view all noteses')
        return redirect(url_for('userlogin'))
    try:
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()[0] #(1,)
        cursor.execute('select notesid,notes_title,notes_content,created_at from notedata where user_id=%s',[user_id]) #[(1,'anc','2026-02-23 2:56:2'),(),()]
        notesdata=cursor.fetchall()
        cursor.close()
    except Exception as e:
        print(e)
        flash('could not fetch notesdetails')
        return redirect(url_for('dashboard'))
    else:
        array_data=[list(i) for i in notesdata]
        columns=['Notesid','Notes Title','Notes_content','created_at']
        array_data.insert(0,columns)
        print(array_data)
        return excel.make_response_from_array(array_data,'xlsx',file_name='exceldata')
@app.route('/search',methods=['POST'])
def search():
    if session.get('user'):
        search_data=request.form['sdata'] #'p'
        strg=['A-Za-z0-9']
        pattern=re.compile(f'^{strg}',re.IGNORECASE)
        if pattern.match(search_data):
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from userdata where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()[0] #(1,)
                cursor.execute('select notesid,notes_title,notes_content,created_at from notedata where user_id=%s and (notes_title like %s or notes_content like %s or created_at like  %s)',[user_id,search_data+'%',search_data+'%',search_data+'%']) #[(1,'anc','2026-02-23 2:56:2'),(),()]
                notesdata=cursor.fetchall()

                cursor.close()
            except Exception as e:
                print(e)
                flash('could not fetch notesdetails')
                return redirect(url_for('dashboard'))
            else:
                return render_template('viewallnotes.html',notesdata=notesdata)
             
        else:
            flash('invalid search data')
            return redirect(url_for('dashboard'))
@app.route('/logout')
def logout():
    if session.get('user'):
        session.pop('user')
        return redirect(url_for('userlogin'))
    else:
        flash('to logout you must login')
        return redirect(url_for('userlogin'))

@app.route('/forgotpwd',methods=['GET','POST'])
def forgotpwd():
    if request.method=='POST':
        useremail=request.form['email']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from userdata where useremail=%s',[useremail])
            email_count=cursor.fetchone() #(1,) or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not verify useremail')
            return redirect(url_for('register'))
        else:
            if email_count[0]==1:
                subject='Reset Link for snm Apllication'
                body=f"use the given Reset link for snm app {url_for('newpassword',data=endata(useremail),_external=True)}"
                send_mail(to=useremail,body=body,subject=subject)
                flash('Reset link has been sent to given mail')
                return redirect(url_for('forgotpwd'))
            elif email_count[0]==0:
                flash('User Email not found')
                return redirect(url_for('forgotpwd'))
    return render_template('forgotpwd.html')
@app.route('/newpassword/<data>',methods=['GET','PUT'])
def newpassword(data):
    if request.method=='PUT':
        print(request.get_json())
        npassword=request.get_json()['password']
        try:
            sdata=dndata(data)
        except Exception as e:
            print(e)
            flash('could not verify email')
            return redirect(url_for('newpassword',data=data))
        else:
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('update userdata set password=%s where useremail=%s',[npassword,sdata])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Could not update password ')
                return redirect(url_for('newpassword',data=data))
            else:
                flash('password successfull')
                return jsonify({"message":"ok"})
    return render_template('newpassword.html',data=data)
if __name__=='__main__':
    app.run()
