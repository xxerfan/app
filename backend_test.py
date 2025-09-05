#!/usr/bin/env python3
"""
Teste completo das APIs do backend Rifas Oficiais
Testa todas as funcionalidades principais da aplicação incluindo autenticação e área do cliente
"""

import requests
import sys
import json
from datetime import datetime

class RifasOficiaisAPITester:
    def __init__(self, base_url="https://rifasoficiais.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_user_id = None
        self.auth_token = None
        self.participacao_id = None
        self.rifa_id = None

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSOU")
        else:
            print(f"❌ {name} - FALHOU")
        
        if details:
            print(f"   📝 {details}")
        print()

    def run_test(self, name, method, endpoint, expected_status=200, data=None, params=None, auth_required=False):
        """Execute a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else self.api_url
        headers = {'Content-Type': 'application/json'}
        
        # Add authorization header if required and token is available
        if auth_required and self.auth_token:
            headers['Authorization'] = f'Bearer {self.auth_token}'
        
        try:
            print(f"🔍 Testando: {name}")
            print(f"   🌐 URL: {url}")
            if auth_required:
                print(f"   🔐 Auth: {'Sim' if self.auth_token else 'Não disponível'}")
            
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, params=params, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            
            success = response.status_code == expected_status
            
            if success:
                try:
                    response_data = response.json()
                    details = f"Status: {response.status_code} | Resposta: {json.dumps(response_data, indent=2, ensure_ascii=False)[:200]}..."
                except:
                    details = f"Status: {response.status_code} | Resposta não-JSON"
            else:
                details = f"Status esperado: {expected_status}, recebido: {response.status_code} | Erro: {response.text[:200]}"
            
            self.log_test(name, success, details)
            return success, response.json() if success and response.content else {}
            
        except requests.exceptions.RequestException as e:
            self.log_test(name, False, f"Erro de conexão: {str(e)}")
            return False, {}
        except Exception as e:
            self.log_test(name, False, f"Erro inesperado: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Teste 1: Health check da API"""
        return self.run_test(
            "Health Check API",
            "GET", 
            "",
            200
        )

    def test_listar_rifas(self):
        """Teste 2: Listar rifas ativas"""
        success, response = self.run_test(
            "Listar Rifas Ativas",
            "GET",
            "rifas",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   📊 Encontradas {len(response)} rifas ativas")
            if len(response) > 0:
                rifa_exemplo = response[0]
                print(f"   🏆 Exemplo - Time: {rifa_exemplo.get('time', 'N/A')}, Vendidos: {rifa_exemplo.get('vendidos', 0)}/{rifa_exemplo.get('total', 0)}")
        
        return success, response

    def test_historia_camisa(self, time="Flamengo"):
        """Teste 3: Gerar história da camisa"""
        return self.run_test(
            f"Gerar História da Camisa - {time}",
            "POST",
            "historia-camisa",
            200,
            params={"time": time}
        )

    def test_criar_usuario(self):
        """Teste 4: Criar usuário teste"""
        timestamp = datetime.now().strftime("%H%M%S")
        usuario_data = {
            "nome": f"Teste Usuario {timestamp}",
            "email": f"teste{timestamp}@rifasoficiais.com",
            "cpf": "12345678901",
            "telefone": "(11) 99999-9999",
            "cidade": "São Paulo",
            "estado": "SP"
        }
        
        success, response = self.run_test(
            "Criar Usuário Teste",
            "POST",
            "usuarios",
            200,
            data=usuario_data
        )
        
        if success and 'id' in response:
            self.created_user_id = response['id']
            print(f"   👤 Usuário criado com ID: {self.created_user_id}")
        
        return success, response

    def test_obter_usuario(self):
        """Teste 5: Obter usuário criado"""
        if not self.created_user_id:
            self.log_test("Obter Usuário", False, "Nenhum usuário foi criado anteriormente")
            return False, {}
        
        return self.run_test(
            "Obter Usuário por ID",
            "GET",
            f"usuarios/{self.created_user_id}",
            200
        )

    def test_ganhadores_recentes(self):
        """Teste 6: Listar ganhadores recentes"""
        return self.run_test(
            "Listar Ganhadores Recentes",
            "GET",
            "ganhadores-recentes",
            200
        )

    def test_historia_times_brasileiros(self):
        """Teste 7: Testar história para vários times brasileiros"""
        times = ["Flamengo", "Corinthians", "Palmeiras", "São Paulo", "Vasco da Gama", "Grêmio", "Internacional", "Cruzeiro"]
        sucessos = 0
        
        for time in times:
            success, response = self.run_test(
                f"História - {time}",
                "POST",
                "historia-camisa",
                200,
                params={"time": time}
            )
            if success:
                sucessos += 1
                if 'historia' in response:
                    print(f"   📖 História gerada: {response['historia'][:100]}...")
        
        print(f"📈 Histórias geradas com sucesso: {sucessos}/{len(times)}")
        return sucessos == len(times)

    def test_apis_invalidas(self):
        """Teste 8: Testar comportamento com dados inválidos"""
        print("🔍 Testando APIs com dados inválidos...")
        
        # Teste história sem parâmetro time
        success1, _ = self.run_test(
            "História sem parâmetro time",
            "POST",
            "historia-camisa",
            400
        )
        
        # Teste usuário inexistente
        success2, _ = self.run_test(
            "Usuário inexistente",
            "GET",
            "usuarios/usuario-inexistente-123",
            404
        )
        
        # Teste rifa inexistente
        success3, _ = self.run_test(
            "Rifa inexistente",
            "GET",
            "rifas/rifa-inexistente-123",
            404
        )
        
        return success1 and success2 and success3

    def run_all_tests(self):
        """Executa todos os testes"""
        print("🚀 INICIANDO TESTES DA API RIFAS OFICIAIS")
        print("=" * 60)
        print(f"🌐 Base URL: {self.base_url}")
        print(f"🔗 API URL: {self.api_url}")
        print("=" * 60)
        print()

        # Testes principais
        self.test_health_check()
        self.test_listar_rifas()
        self.test_historia_camisa("Flamengo")
        self.test_criar_usuario()
        self.test_obter_usuario()
        self.test_ganhadores_recentes()
        
        # Testes adicionais
        self.test_historia_times_brasileiros()
        self.test_apis_invalidas()

        # Relatório final
        print("=" * 60)
        print("📊 RELATÓRIO FINAL DOS TESTES")
        print("=" * 60)
        print(f"✅ Testes aprovados: {self.tests_passed}")
        print(f"❌ Testes falharam: {self.tests_run - self.tests_passed}")
        print(f"📈 Total de testes: {self.tests_run}")
        print(f"🎯 Taxa de sucesso: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("\n🎉 TODOS OS TESTES PASSARAM! API está funcionando perfeitamente.")
            return 0
        else:
            print(f"\n⚠️  {self.tests_run - self.tests_passed} teste(s) falharam. Verifique os logs acima.")
            return 1

def main():
    """Função principal"""
    tester = RifasOficiaisAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())