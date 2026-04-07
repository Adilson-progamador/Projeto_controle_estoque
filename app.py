import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps

app = Flask(__name__)
app.secret_key = "chave_mestra_do_mercado_2026"


def get_db_connection():
    conn = sqlite3.connect('produto.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Garante que a estrutura do banco esteja pronta ao iniciar"""
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                data_validade TEXT NOT NULL,
                peso REAL NOT NULL,
                preco REAL NOT NULL
            )
        ''')
    print("Banco de dados verificado/inicializado.")

init_db()


def admin_required(f):
    """
    Bloqueia o acesso se o usuário não for o Admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        usuario = session.get('usuario')
        # Verifica se está logado e se o CPF é o de Admin
        if not usuario or usuario.get('cpf') != '00000000000':
            flash("Acesso Negado! Esta área é restrita ao administrador.", "erro")
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

#Página Inicial (Acesso Público, mas com restrições a quem não for o admin)
@app.route('/')
def index():
    termo_busca = request.args.get('search', '').strip()
    conn = get_db_connection()

    if termo_busca:
        query = "SELECT * FROM produtos WHERE nome LIKE ?"
        produtos = conn.execute(query, ('%' + termo_busca + '%',)).fetchall()
    else:
        produtos = conn.execute("SELECT * FROM produtos").fetchall()

    conn.close()
    return render_template('index.html', produtos=produtos)

@app.route('/login', methods=['POST'])
def login():
    nome = request.form.get('nome')
    cpf = request.form.get('cpf')
    # Salva na sessão (simulando um login)
    session['usuario'] = {'nome': nome, 'cpf': cpf}
    flash(f"Bem-vindo, {nome}!")
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.pop('usuario', None)
    return redirect(url_for('index'))

# 2. Cadastro (APENAS ADMIN)
@app.route('/cadastro', methods=['GET', 'POST'])
@admin_required
def cadastro():
    if request.method == 'POST':
        nome = request.form.get('nome')
        data = request.form.get('data')
        peso = request.form.get('peso')
        preco = request.form.get('preco')

        if not nome or not preco:
            flash("Erro: Nome e Preço são obrigatórios!", "erro")
            return redirect(url_for('cadastro'))

        try:
            conn = get_db_connection()
            conn.execute('INSERT INTO produtos (nome, data_validade, peso, preco) VALUES (?,?,?,?)',
                         (nome, data, peso, preco))
            conn.commit()
            conn.close()
            flash("Produto cadastrado com sucesso!", "sucesso")
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"Erro ao salvar no banco: {str(e)}", "erro")
            return redirect(url_for('cadastro'))
    
    return render_template('cadastro.html')

#Detalhes (Acesso Público)
@app.route('/detalhe/<int:id>')
def detalhe(id):
    conn = get_db_connection()
    produto = conn.execute('SELECT * FROM produtos WHERE id = ?', (id,)).fetchone()
    conn.close()

    if not produto:
        flash("Produto não encontrado!", "erro")
        return redirect(url_for('index'))
    
    return render_template('detalhe.html', produto=produto)

#Deletar (APENAS ADMIN)
@app.route('/deletar/<int:id>', methods=['POST'])
@admin_required
def deletar(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM produtos WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash("Produto removido permanentemente!", "sucesso")
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)