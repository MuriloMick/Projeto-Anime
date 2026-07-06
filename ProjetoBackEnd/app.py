from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from config import DATABASE, UPLOAD_FOLDER, SECRET_KEY
from database import get_db_connection, init_db

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Inicializa o banco de dados de forma limpa usando o database.py
init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/historia')
def historia():
    return render_template('pages/historia.html')

@app.route('/personagens')
def personagens():
    return render_template('pages/personagens.html')

@app.route('/especies')
def especies():
    return render_template('pages/especies.html')

@app.route('/herois')
def herois():
    return render_template('pages/herois.html') 

@app.route('/viloes')
def viloes():
    return render_template('pages/viloes.html') 

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = generate_password_hash(request.form['senha'])
        foto = request.files['foto']

        nome_foto = secure_filename(foto.filename)
        if nome_foto != '':
            foto.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_foto))
        else:
            nome_foto = 'default.png'

        try:
            conn = get_db_connection()
            conn.execute('''
                INSERT INTO users(nome, email, senha, foto)
                VALUES(?, ?, ?, ?)
            ''', (nome, email, senha, nome_foto))
            conn.commit()
            conn.close()
            return redirect('/login')
        except:
            return "Este e-mail já está cadastrado.", 400

    return render_template('cadastro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['senha'], senha):
            session['user_id'] = user['id']
            session['nome'] = user['nome']
            session['foto'] = user['foto']
            session['admin'] = user['is_admin']
            return redirect('/perfil')

    return render_template('login.html')

@app.route('/perfil')
def perfil():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('perfil.html')

@app.route('/editar', methods=['GET', 'POST'])
def editar():
    # Verifica se o usuário está logado
    if 'user_id' not in session:
        return redirect('/login')

    # Obtém as informações atuais do usuário do banco de dados
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()

    # Processa o formulário quando o usuário clica em "Salvar Alterações"
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        # Obtém o arquivo de foto enviado, se houver. Usa .get para evitar erro se o campo não existir
        foto = request.files.get('foto')

        # Verifica se uma nova foto foi selecionada
        if foto and foto.filename != '':
            # Se uma nova foto foi enviada, processe-a
            nome_foto = secure_filename(foto.filename)
            foto.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_foto))
            
            # Atualiza o banco de dados incluindo o novo nome da foto
            conn.execute('''
                UPDATE users
                SET nome=?, email=?, foto=?
                WHERE id=?
            ''', (nome, email, nome_foto, session['user_id']))
            conn.commit()
            
            # Atualiza a imagem na sessão para que o usuário a veja em todas as páginas
            session['foto'] = nome_foto
        
        else:
            # Se nenhuma nova foto foi enviada, atualize apenas o nome e o e-mail
            conn.execute('''
                UPDATE users
                SET nome=?, email=?
                WHERE id=?
            ''', (nome, email, session['user_id']))
            conn.commit()
        
        # Atualiza o nome na sessão também
        session['nome'] = nome
        conn.close()
        
        # Redireciona de volta para a página de perfil após a atualização bem-sucedida
        return redirect('/perfil')

    # Se o método for GET, exiba o formulário preenchido com os dados atuais
    conn.close()
    return render_template('editar.html', user=user)

@app.route('/admin')
def admin():
    if 'user_id' not in session or session.get('admin') != 1:
        return redirect('/')

    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('admin.html', users=users)

@app.route('/edit_password/<int:id>', methods=['POST'])
def edit_password(id):
    if 'user_id' not in session or session.get('admin') != 1:
        return redirect('/')

    nova_senha = request.form.get('nova_senha')
    if nova_senha:
        senha_hash = generate_password_hash(nova_senha)
        conn = get_db_connection()
        conn.execute('UPDATE users SET senha=? WHERE id=?', (senha_hash, id))
        conn.commit()
        conn.close()
        
    return redirect('/admin')

@app.route('/delete/<int:id>', methods=['POST'])
def delete_user(id):
    if 'user_id' not in session or session.get('admin') != 1:
        return redirect('/')

    # Impede o administrador de se eliminar a si próprio
    if id == session['user_id']:
        return redirect('/admin')

    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id=?', (id,))
    conn.commit()
    conn.close()
    
    return redirect('/admin')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)