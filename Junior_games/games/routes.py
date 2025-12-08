import os
from flask import Blueprint, render_template, request, redirect, url_for, current_app, session, flash
from werkzeug.utils import secure_filename
from .models import Jogo, Carrinho, Pedido, ItemPedido
from .extensions import db
from sqlalchemy.orm import joinedload
import random
import string
from datetime import timezone, timedelta
from functools import wraps # Necessário para o decorador de login

# Blueprint único
app_routes = Blueprint('app_routes', __name__)

# -------------------------------
# Função para proteger rotas admin
# -------------------------------
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Se a chave 'admin' não estiver na sessão, redireciona para login
        if not session.get('admin'):
            return redirect(url_for('app_routes.admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# -------------------------------
# LOGIN / LOGOUT DO ADMIN
# -------------------------------
@app_routes.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # Se já estiver logado, redireciona para o painel
    if session.get('admin'):
        return redirect(url_for('app_routes.admin_dashboard'))

    if request.method == 'POST':
        usuario = request.form.get('usuario', '')
        senha = request.form.get('senha', '')

        # Credenciais fixas (substitua por autenticação em DB quando quiser)
        if usuario == 'admin' and senha == '1234':
            session['admin'] = True # Marca na sessão que é admin
            return redirect(url_for('app_routes.admin_dashboard'))
        else:
            return render_template('admin_login.html', erro="Usuário ou senha incorretos")

    return render_template('admin_login.html')


@app_routes.route('/admin/logout')
def admin_logout():
    session.pop('admin', None) # Remove a chave da sessão
    return redirect(url_for('app_routes.homepage'))


# -------------------------------
# HOME DO ADMIN (DASHBOARD) - PROTEGIDA
# -------------------------------
@app_routes.route('/admin/dashboard')
@admin_required # Protege esta rota
def admin_dashboard():
    return render_template('admin_dashboard.html')


# -------------------------------
# ROTA DA HOME DO SITE (PÚBLICA)
# -------------------------------
@app_routes.route('/')
def homepage():
    return render_template('homepage.html')


# -------------------------------
# ROTA DO CARRINHO (PÚBLICA)
# -------------------------------
@app_routes.route('/carrinho')
def carrinho():
    itens_carrinho = Carrinho.query.options(db.joinedload(Carrinho.jogo)).all()
    subtotal = 0
    for item in itens_carrinho:
        subtotal += item.jogo.preco * item.quantidade
    return render_template('carrinho.html', itens_carrinho=itens_carrinho, subtotal=subtotal)


# --- ROTAS DE ADICIONAR/ATUALIZAR/EXCLUIR DO CARRINHO ---
@app_routes.route('/adicionar-carrinho/<int:jogo_id>', methods=['POST'])
def adicionar_ao_carrinho(jogo_id):
    item = Carrinho.query.filter_by(jogo_id=jogo_id).first()
    if item:
        item.quantidade += 1
    else:
        novo_item = Carrinho(jogo_id=jogo_id, quantidade=1)
        db.session.add(novo_item)
    db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


@app_routes.route('/atualizar-carrinho/<int:item_id>/<string:acao>')
def atualizar_carrinho(item_id, acao):
    item = Carrinho.query.get(item_id)
    if item:
        if acao == 'aumentar':
            item.quantidade += 1
        elif acao == 'diminuir':
            item.quantidade -= 1
            if item.quantidade < 1:
                db.session.delete(item)
    db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


@app_routes.route('/excluir-item/<int:item_id>')
def excluir_item_carrinho(item_id):
    item = Carrinho.query.get(item_id)
    if item:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


# -------------------------------
# CATALOGO (PÚBLICA)
# -------------------------------
@app_routes.route('/jogos/<plataforma_escolhida>')
def catalogo(plataforma_escolhida):
    jogos_filtrados = Jogo.query.filter_by(plataforma=plataforma_escolhida).all()
    plataforma_info = {
        "ps2": "PlayStation 2", "ps3": "PlayStation 3", "ps4": "PlayStation 4",
        "ps5": "PlayStation 5", "xbox360": "Xbox 360", "xboxone": "Xbox One"
    }
    titulo_pagina = f"Jogos de {plataforma_info.get(plataforma_escolhida, plataforma_escolhida)}"
    return render_template('catalogo.html', jogos=jogos_filtrados, titulo_pagina=titulo_pagina)


# -------------------------------
# FINALIZAR PEDIDO (PÚBLICA)
# -------------------------------
@app_routes.route('/finalizar-pedido', methods=['POST'])
def finalizar_pedido():
    tipo_entrega = request.form.get('tipo_entrega')
    endereco_entrega = request.form.get('endereco', None)
    nome_comprador = request.form.get('nome_comprador')
    telefone_comprador = request.form.get('telefone_comprador')
    cpf_comprador = request.form.get('cpf_comprador')

    valor_frete = 10.0 if tipo_entrega == 'frete' else 0.0

    itens_carrinho = Carrinho.query.options(db.joinedload(Carrinho.jogo)).all()
    if not itens_carrinho:
        return redirect(url_for('app_routes.homepage'))

    subtotal = 0
    for item in itens_carrinho:
        subtotal += item.jogo.preco * item.quantidade

    valor_total = subtotal + valor_frete

    novo_pedido = Pedido(
        valor_frete=valor_frete,
        valor_total=valor_total,
        tipo_entrega=tipo_entrega,
        endereco_entrega=endereco_entrega,
        nome_comprador=nome_comprador,
        telefone_comprador=telefone_comprador,
        cpf_comprador=cpf_comprador
    )
    db.session.add(novo_pedido)
    db.session.commit()

    for item_carrinho in itens_carrinho:
        item_pedido = ItemPedido(
            pedido_id=novo_pedido.id,
            jogo_id=item_carrinho.jogo_id,
            quantidade=item_carrinho.quantidade,
            preco_unitario=item_carrinho.jogo.preco
        )
        db.session.add(item_pedido)
        db.session.delete(item_carrinho)

    db.session.commit()
    return redirect(url_for('app_routes.pagamento_pix', pedido_id=novo_pedido.id))


# -------------------------------
# PAGAMENTO PIX (PÚBLICA)
# -------------------------------
@app_routes.route('/pagar-pix/<int:pedido_id>')
def pagamento_pix(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    letras_aleatorias = ''.join(random.choices(string.ascii_uppercase + string.digits, k=25))
    pix_fake = f"000201260014br.gov.bcb.pix0136{letras_aleatorias}5204000053039865802BR5915Junior Games{pedido.id}6009SAOPAULO62070503***6304E7C4"
    return render_template('pagamento_pix.html', pedido=pedido, pix_fake=pix_fake)


# -------------------------------
# CONFIRMAÇÃO DE PEDIDO (PÚBLICA)
# -------------------------------
@app_routes.route('/pedido-confirmado/<int:pedido_id>')
def pedido_confirmado(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    return render_template('pedido_confirmado.html', pedido=pedido)


# -------------------------------
# ADMIN: ADICIONAR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/adicionar', methods=['GET', 'POST'])
@admin_required # Protege esta rota
def admin_adicionar():
    if request.method == 'POST':
        nome = request.form.get('nome')
        plataforma = request.form.get('plataforma')
        preco_str = request.form.get('preco', '0').replace(',', '.')
        try:
            preco = float(preco_str)
        except ValueError:
            preco = 0.0
        descricao = request.form.get('descricao')
        imagem = request.files.get('imagem')

        if imagem and imagem.filename:
            nome_arquivo = secure_filename(imagem.filename)
            caminho = os.path.join(current_app.root_path, 'static', 'imagens', 'jogos', nome_arquivo)
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            imagem.save(caminho)

            novo_jogo = Jogo(
                nome=nome,
                plataforma=plataforma,
                preco=preco,
                descricao=descricao,
                imagem=nome_arquivo
            )
            db.session.add(novo_jogo)
            db.session.commit()
            # Redireciona para o Dashboard após adicionar
            return redirect(url_for('app_routes.admin_jogos')) 

    return render_template('admin_adicionar.html')


# -------------------------------
# ADMIN: VER PEDIDOS (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/pedidos')
@admin_required # Protege esta rota
def admin_pedidos():
    pedidos = Pedido.query.options(
        db.joinedload(Pedido.itens).joinedload(ItemPedido.jogo)
    ).order_by(Pedido.data_pedido.desc()).all()
    
    fuso_horario_brasil = timezone(timedelta(hours=-3))
    for pedido in pedidos:
        if pedido.data_pedido:
            data_utc = pedido.data_pedido.replace(tzinfo=timezone.utc)
            pedido.data_pedido_local = data_utc.astimezone(fuso_horario_brasil)
            
    return render_template('admin_pedidos.html', pedidos=pedidos)


# -------------------------------
# ADMIN: MARCAR PEDIDO COMO CONCLUÍDO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/pedido/concluir/<int:pedido_id>')
@admin_required # Protege esta rota
def concluir_pedido(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    pedido.status = 'Concluído'
    db.session.commit()
    return redirect(url_for('app_routes.admin_pedidos'))


# -------------------------------
# ADMIN: GERENCIAR JOGOS (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogos')
@admin_required # Protege esta rota
def admin_jogos():
    jogos = Jogo.query.order_by(Jogo.plataforma, Jogo.nome).all()
    return render_template('admin_jogos.html', jogos=jogos)


# -------------------------------
# ADMIN: EXCLUIR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogo/excluir/<int:jogo_id>')
@admin_required # Protege esta rota
def admin_excluir_jogo(jogo_id):
    jogo = Jogo.query.get_or_404(jogo_id)
    db.session.delete(jogo)
    db.session.commit()
    return redirect(url_for('app_routes.admin_jogos'))


# -------------------------------
# ADMIN: EDITAR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogo/editar/<int:jogo_id>', methods=['GET', 'POST'])
@admin_required # Protege esta rota
def admin_editar_jogo(jogo_id):
    jogo = Jogo.query.get_or_404(jogo_id)
    if request.method == 'POST':
        jogo.nome = request.form.get('nome')
        jogo.plataforma = request.form.get('plataforma')
        preco_str = request.form.get('preco', '0').replace(',', '.')
        try:
            jogo.preco = float(preco_str)
        except ValueError:
            pass
        jogo.descricao = request.form.get('descricao')
        
        imagem = request.files.get('imagem')
        if imagem and imagem.filename:
            nome_arquivo = secure_filename(imagem.filename)
            caminho = os.path.join(current_app.root_path, 'static', 'imagens', 'jogos', nome_arquivo)
            imagem.save(caminho)
            jogo.imagem = nome_arquivo
            
        db.session.commit()
        return redirect(url_for('app_routes.admin_jogos'))
        
    return render_template('admin_editar_jogo.html', jogo=jogo)