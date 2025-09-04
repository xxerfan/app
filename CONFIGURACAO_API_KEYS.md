# 🔑 CONFIGURAÇÃO DE CHAVES API - RIFAS OFICIAIS

## ⚠️ IMPORTANTE: Este sistema usa chaves simuladas para desenvolvimento

Para colocar em produção, você precisará substituir as chaves simuladas pelas suas chaves reais nos locais indicados abaixo.

---

## 🎯 LOCAIS PARA ALTERAR AS CHAVES

### 1. Backend - Arquivo: `/app/backend/server.py`

**Linhas 30-33:**
```python
# ===== CHAVES SIMULADAS - ALTERE AQUI SUAS CHAVES REAIS =====
GEMINI_API_KEY = "AIzaSyDEMO_FAKE_GEMINI_KEY_12345"  # 🔑 ALTERE: Sua chave real do Gemini API
MERCADO_PAGO_ACCESS_TOKEN = "APP_USR-DEMO_FAKE_MP_TOKEN_67890"  # 🔑 ALTERE: Seu token real do Mercado Pago
MERCADO_PAGO_PUBLIC_KEY = "APP_USR-DEMO_FAKE_MP_PUBLIC_12345"  # 🔑 ALTERE: Sua chave pública real do Mercado Pago
```

### 2. Backend - Arquivo: `/app/backend/.env`

**Linhas 5-10:**
```env
# 🔑 CHAVES DE API - ALTERE AQUI PARA SUAS CHAVES REAIS
# Gemini API Key (obtenha em: https://aistudio.google.com/app/apikey)
GEMINI_API_KEY="AIzaSyDEMO_FAKE_GEMINI_KEY_12345"

# Mercado Pago Credentials (obtenha em: https://www.mercadopago.com.br/developers)
MERCADO_PAGO_ACCESS_TOKEN="APP_USR-DEMO_FAKE_MP_TOKEN_67890"
MERCADO_PAGO_PUBLIC_KEY="APP_USR-DEMO_FAKE_MP_PUBLIC_12345"
```

---

## 🔧 COMO OBTER AS CHAVES REAIS

### 1. 🤖 Google Gemini API
1. Acesse: https://aistudio.google.com/app/apikey
2. Faça login com sua conta Google
3. Clique em "Create API Key"
4. Copie a chave gerada
5. Substitua `AIzaSyDEMO_FAKE_GEMINI_KEY_12345` pela sua chave real

### 2. 💳 Mercado Pago
1. Acesse: https://www.mercadopago.com.br/developers
2. Faça login em sua conta Mercado Pago
3. Vá em "Suas integrações" > "Criar aplicação"
4. Configure sua aplicação
5. Copie:
   - **Access Token** (usado para processar pagamentos)
   - **Public Key** (usado no frontend)
6. Substitua os valores simulados pelas suas chaves reais

---

## 🚀 CONFIGURAÇÃO PARA PRODUÇÃO

### Passo 1: Substitua as chaves
- Altere todas as ocorrências marcadas com 🔑 pelos valores reais

### Passo 2: Descomente o código real da API
No arquivo `/app/backend/server.py`:

**Para Gemini API (linha ~70):**
```python
# Descomente este bloco e comente o código simulado
"""
try:
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    headers = {
        'Content-Type': 'application/json',
        'X-goog-api-key': GEMINI_API_KEY  # 🔑 SUA CHAVE REAL AQUI
    }
    # ... resto do código
"""
```

**Para Mercado Pago (linha ~120):**
```python
# Descomente este bloco e comente o código simulado
"""
try:
    url = "https://api.mercadopago.com/v1/payments"
    headers = {
        'Authorization': f'Bearer {MERCADO_PAGO_ACCESS_TOKEN}',  # 🔑 SEU TOKEN REAL AQUI
        'Content-Type': 'application/json'
    }
    # ... resto do código
"""
```

### Passo 3: Reinicie os serviços
```bash
sudo supervisorctl restart backend
```

---

## 📋 CHECKLIST PRÉ-PRODUÇÃO

- [ ] ✅ Gemini API Key configurada
- [ ] ✅ Mercado Pago Access Token configurado  
- [ ] ✅ Mercado Pago Public Key configurado
- [ ] ✅ Código simulado comentado
- [ ] ✅ Código real das APIs descomentado
- [ ] ✅ Serviços reiniciados
- [ ] ✅ Testes realizados com chaves reais

---

## 🔒 SEGURANÇA

⚠️ **NUNCA** commite suas chaves reais no Git!

- Mantenha as chaves apenas nos arquivos `.env`
- Use variáveis de ambiente em produção
- Configure o `.gitignore` para ignorar arquivos `.env`

---

## 🆘 SUPORTE

Se tiver dúvidas sobre a configuração das APIs:

1. **Gemini API**: https://ai.google.dev/docs
2. **Mercado Pago**: https://www.mercadopago.com.br/developers/pt/docs
3. **Documentação do projeto**: consulte os comentários no código

---

**✨ Criado para facilitar sua configuração!**