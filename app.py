from flask import Flask, render_template, request, redirect, url_for, session, abort, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Game
import os

app = Flask(__name__)
app.secret_key = 'chave_ultra_secreta'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

# Redireciona a raiz para o login ou para a página correta se logado
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('admin' if session.get('is_admin') else 'index'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            session.update({
                'user_id': user.id, 
                'username': user.username, 
                'is_admin': user.is_admin
            })
            # Se for admin, vai para /admin, se não, vai para /catalogo (index)
            return redirect(url_for('admin' if user.is_admin else 'index'))
        flash('Credenciais incorretas!')
    return render_template('login.html')

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        username = request.form['username']
        if User.query.filter_by(username=username).first():
            flash('Usuário já existe!')
            return redirect(url_for('registro'))
        
        novo_user = User(
            username=username, 
            password_hash=generate_password_hash(request.form['password']), 
            is_admin=False
        )
        db.session.add(novo_user)
        db.session.commit()
        flash('Conta criada! Faça login.')
        return redirect(url_for('login'))
    return render_template('registro.html')

@app.route('/catalogo')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
        
    return render_template('index.html', jogos=Game.query.all(), user=user)

# --- ROTA DE ADMIN QUE ESTAVA FALTANDO ---
@app.route('/admin')
def admin():
    if 'user_id' not in session or not session.get('is_admin'):
        abort(403) # Proíbe acesso se não for admin
    
    usuarios = User.query.filter_by(is_admin=False).all()
    return render_template('admin.html', usuarios=usuarios)

@app.route('/favoritar/<int:game_id>')
def favoritar(game_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
        
    jogo = Game.query.get_or_404(game_id)
    
    if jogo in user.jogos_favoritos:
        user.jogos_favoritos.remove(jogo)
    else:
        user.jogos_favoritos.append(jogo)
    
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Cria Admin se não existir
        if not User.query.filter_by(username='admin').first():
            admin_master = User(
                username='admin', 
                password_hash=generate_password_hash('admin123'), 
                is_admin=True
            )
            db.session.add(admin_master)
        
        # Jogos com os seus links
        jogos_dados = [
            ("The Witcher 3", "Um RPG de mundo aberto.", "https://upload.wikimedia.org/wikipedia/pt/0/06/TW3_Wild_Hunt.png"),
            ("Hollow Knight", "Aventura épica em um reino de insetos.", "https://upload.wikimedia.org/wikipedia/en/d/de/Hollow_Knight_2026_cover_art.jpg"),
            ("Stardew Valley", "Simulador de fazenda relaxante.", "https://upload.wikimedia.org/wikipedia/en/f/fd/Logo_of_Stardew_Valley.png"),
            ("God of War Ragnarok", "Kratos e Atreus no fim dos tempos nórdicos.", "https://upload.wikimedia.org/wikipedia/pt/a/a5/God_of_War_Ragnar%C3%B6k_capa.jpg"),
            ("Valorant", "Shooter tático competitivo.", "https://mediaproxy.tvtropes.org/width/1200/https://static.tvtropes.org/pmwiki/pub/images/valo2.png"),
            ("Red Dead Redemption 2", "Épico de faroeste da Rockstar.", "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS6Zw3ba8igTlqTD-rCWWQgpjA1dFwTv0DV3w&s"),
            ("Minecraft", "Construção e sobrevivência em blocos.", "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQEEvFIKXrKOJuOYTRQisa_w-digVJN3v7-RA&s"),
            ("Fortnite", "Battle Royale com construções.", "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSGw6esxUXJKPBsvlJOR4Oi1ELNhF03OYVqDA&s"),
            ("Rematch", "Desafios intensos de gameplay.", "https://store-images.s-microsoft.com/image/apps.51500.14036668029170653.97838000-87b6-4a56-9c79-e4eddcea3b6f.af638a10-8481-45d3-9a46-0be4a02a01d5"),
            ("Hades", "Fuja do submundo grego.", "https://upload.wikimedia.org/wikipedia/en/c/cc/Hades_cover_art.jpg")
        ]

        for titulo, desc, link in jogos_dados:
            if not Game.query.filter_by(title=titulo).first():
                db.session.add(Game(title=titulo, description=desc, image_url=link))
        
        db.session.commit()
    app.run(debug=True)