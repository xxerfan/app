import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';

// 🔑 CONFIGURAÇÃO DE API - Não altere, usa a variável de ambiente
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Componente principal da landing page
function App() {
  const [rifas, setRifas] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalAberto, setModalAberto] = useState(false);
  const [timeModal, setTimeModal] = useState('');
  const [historiaModal, setHistoriaModal] = useState('');
  const [carregandoHistoria, setCarregandoHistoria] = useState(false);

  // Dados FAQ
  const faqData = [
    {
      pergunta: "O site é seguro?",
      resposta: "Sim! Utilizamos as melhores práticas de segurança do mercado e processamos pagamentos via PIX, que é o método mais seguro disponível hoje. Seus dados estão protegidos."
    },
    {
      pergunta: "Como recebo o prêmio?",
      resposta: "O ganhador recebe um código único por e-mail e WhatsApp. Basta apresentar esse código junto com um documento de identificação na loja oficial do clube parceiro para retirar o vale-compras de R$ 500 e escolher sua camisa."
    },
    {
      pergunta: "Posso comprar mais de um número?",
      resposta: "Sim, você pode comprar quantos números desejar para aumentar suas chances. A limitação de um número por CPF foi removida para esta nova fase."
    },
    {
      pergunta: "Quando o sorteio acontece?",
      resposta: "O sorteio é 100% automático e acontece imediatamente após a venda do último dos 1.200 números. O resultado é divulgado na hora em nosso site e o ganhador é notificado."
    }
  ];

  // Ganhadores simulados
  const ganhadores = [
    { nome: "João S.", cidade: "Rio de Janeiro", estado: "RJ", time: "Flamengo", cor: "bg-red-100 text-red-700" },
    { nome: "Maria P.", cidade: "São Paulo", estado: "SP", time: "Corinthians", cor: "bg-slate-200 text-slate-700" },
    { nome: "Carlos F.", cidade: "Belo Horizonte", estado: "MG", time: "Atlético-MG", cor: "bg-slate-900 text-white" },
    { nome: "Ana L.", cidade: "Porto Alegre", estado: "RS", time: "Grêmio", cor: "bg-blue-100 text-blue-700" },
    { nome: "Pedro M.", cidade: "Salvador", estado: "BA", time: "Bahia", cor: "bg-red-100 text-red-700" }
  ];

  // Carregar rifas da API
  useEffect(() => {
    carregarRifas();
  }, []);

  const carregarRifas = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/rifas`);
      setRifas(response.data);
    } catch (error) {
      console.error('Erro ao carregar rifas:', error);
    } finally {
      setLoading(false);
    }
  };

  // Gerar história da camisa
  const gerarHistoria = async (time) => {
    try {
      setTimeModal(time);
      setModalAberto(true);
      setCarregandoHistoria(true);
      setHistoriaModal('');

      const response = await axios.post(`${API}/historia-camisa?time=${encodeURIComponent(time)}`);
      setHistoriaModal(response.data.historia);
    } catch (error) {
      console.error('Erro ao gerar história:', error);
      setHistoriaModal('Não foi possível gerar a história desta camisa no momento. Por favor, tente novamente mais tarde.');
    } finally {
      setCarregandoHistoria(false);
    }
  };

  // Fechar modal
  const fecharModal = () => {
    setModalAberto(false);
    setTimeout(() => {
      setTimeModal('');
      setHistoriaModal('');
    }, 300);
  };

  // Componente FAQ Item
  const FAQItem = ({ pergunta, resposta, index }) => {
    const [expandido, setExpandido] = useState(false);

    return (
      <div className="border border-slate-200 rounded-lg">
        <h2>
          <button
            type="button"
            className="flex items-center justify-between w-full p-5 font-semibold text-left hover:bg-slate-50 transition-colors"
            onClick={() => setExpandido(!expandido)}
          >
            <span>{pergunta}</span>
            <span className={`transform transition-transform duration-300 ${expandido ? 'rotate-180' : ''}`}>
              ▼
            </span>
          </button>
        </h2>
        <div
          className={`overflow-hidden transition-all duration-300 ease-out ${
            expandido ? 'max-h-96' : 'max-h-0'
          }`}
        >
          <div className="p-5 pt-0 text-slate-600">
            <p>{resposta}</p>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white/90 backdrop-blur-lg sticky top-0 z-50 shadow-sm">
        <nav className="container mx-auto px-6 py-4 flex justify-between items-center">
          <a href="#" className="text-2xl font-bold text-emerald-600">
            ⚽ Rifas Oficiais
          </a>
          <div className="hidden md:flex items-center space-x-6 font-medium">
            <a href="#rifas" className="text-slate-600 hover:text-emerald-600 transition-colors">
              Rifas Ativas
            </a>
            <a href="#como-funciona" className="text-slate-600 hover:text-emerald-600 transition-colors">
              Como Funciona
            </a>
            <a href="#ganhadores" className="text-slate-600 hover:text-emerald-600 transition-colors">
              Ganhadores
            </a>
            <a href="#faq" className="text-slate-600 hover:text-emerald-600 transition-colors">
              FAQ
            </a>
          </div>
          <a
            href="#rifas"
            className="bg-emerald-500 text-white font-bold px-5 py-2.5 rounded-lg hover:bg-emerald-600 transition-transform hover:scale-105 shadow-md"
          >
            Participar
          </a>
        </nav>
      </header>

      <main>
        {/* Hero Section */}
        <section
          id="hero"
          className="relative text-white py-24 md:py-40 bg-cover bg-center"
          style={{
            backgroundImage: `linear-gradient(rgba(0, 0, 0, 0.6), rgba(0, 0, 0, 0.6)), url('https://images.unsplash.com/photo-1515523110822-9331ac78b7b3?q=80&w=1920&auto=format&fit=crop')`
          }}
        >
          <div className="container mx-auto px-6 text-center">
            <h1 className="text-4xl md:text-6xl font-extrabold leading-tight tracking-tighter">
              A camisa oficial do seu time<br />por apenas{' '}
              <span className="text-emerald-300">R$ 1,00</span>
            </h1>
            <p className="mt-6 text-lg md:text-xl text-slate-200 max-w-2xl mx-auto">
              Participe de sorteios rápidos, seguros e 100% oficiais. O prêmio é um vale-compras de R$ 500 para retirar sua camisa na loja do clube!
            </p>
            <a
              href="#rifas"
              className="mt-10 inline-block bg-white text-emerald-600 font-bold text-lg px-10 py-4 rounded-lg hover:bg-emerald-50 transition-transform hover:scale-105 shadow-xl"
            >
              Escolher minha Rifa
            </a>
          </div>
        </section>

        {/* Como Funciona */}
        <section id="como-funciona" className="py-20 md:py-28">
          <div className="container mx-auto px-6">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-slate-900">
                É fácil e rápido participar
              </h2>
              <p className="mt-4 text-lg text-slate-600 max-w-2xl mx-auto">
                Em apenas 3 passos você já está concorrendo.
              </p>
            </div>
            <div className="grid md:grid-cols-3 gap-10 md:gap-6 max-w-5xl mx-auto">
              <div className="text-center">
                <div className="w-20 h-20 mx-auto bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center text-3xl font-bold mb-5">
                  1
                </div>
                <h3 className="text-xl font-semibold">Escolha a Rifa</h3>
                <p className="text-slate-600 mt-2">
                  Navegue pelas rifas ativas e escolha a camisa do seu time do coração.
                </p>
              </div>
              <div className="text-center">
                <div className="w-20 h-20 mx-auto bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center text-3xl font-bold mb-5">
                  2
                </div>
                <h3 className="text-xl font-semibold">Compre seu Número</h3>
                <p className="text-slate-600 mt-2">
                  Pague apenas R$ 1,00 via PIX de forma rápida e segura. É um número por CPF em cada sorteio.
                </p>
              </div>
              <div className="text-center">
                <div className="w-20 h-20 mx-auto bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center text-3xl font-bold mb-5">
                  3
                </div>
                <h3 className="text-xl font-semibold">Aguarde e Concorra</h3>
                <p className="text-slate-600 mt-2">
                  Assim que os 1.200 números são vendidos, o sorteio é realizado e o ganhador é notificado na hora!
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Rifas Ativas */}
        <section id="rifas" className="py-20 md:py-28 bg-slate-100">
          <div className="container mx-auto px-6">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-slate-900">
                Rifas Ativas
              </h2>
              <p className="mt-4 text-lg text-slate-600 max-w-2xl mx-auto">
                Estas são as camisas que estão esperando por um novo dono. Garanta seu número!
              </p>
            </div>
            
            {loading ? (
              <div className="text-center py-10">
                <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-500"></div>
                <p className="mt-4 text-slate-600">Carregando rifas...</p>
              </div>
            ) : (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-8">
                {rifas.map((rifa) => {
                  const percentage = (rifa.vendidos / rifa.total) * 100;
                  return (
                    <div
                      key={rifa.id}
                      className="bg-white rounded-xl shadow-lg overflow-hidden flex flex-col transform hover:-translate-y-2 transition-transform duration-300"
                    >
                      <img
                        src={rifa.imagem_url}
                        alt={`Camisa do ${rifa.time}`}
                        className="w-full h-56 object-cover"
                      />
                      <div className="p-6 flex flex-col flex-grow">
                        <h3 className="text-2xl font-bold">{rifa.time}</h3>
                        <div className="mt-4 flex-grow">
                          <div className="flex justify-between items-center text-sm font-medium text-slate-600 mb-1">
                            <span>{rifa.vendidos.toLocaleString('pt-BR')} / {rifa.total.toLocaleString('pt-BR')}</span>
                            <span>{percentage.toFixed(0)}%</span>
                          </div>
                          <div className="w-full bg-slate-200 rounded-full h-2.5">
                            <div
                              className="bg-emerald-500 h-2.5 rounded-full transition-all duration-500"
                              style={{ width: `${percentage}%` }}
                            ></div>
                          </div>
                        </div>
                        <div className="mt-auto pt-6">
                          <button
                            className="block text-center w-full bg-emerald-500 text-white font-bold py-3 rounded-lg hover:bg-emerald-600 transition-colors shadow-md"
                            onClick={() => alert(`Funcionalidade de compra para ${rifa.time} será implementada em breve!`)}
                          >
                            Comprar por R$ 1,00
                          </button>
                          <button
                            className="mt-3 w-full bg-slate-200 text-slate-800 font-semibold py-2.5 rounded-lg hover:bg-slate-300 transition-colors text-sm flex items-center justify-center gap-2"
                            onClick={() => gerarHistoria(rifa.time)}
                          >
                            ✨ Gerar História da Camisa
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        {/* Ganhadores */}
        <section id="ganhadores" className="py-20 md:py-28">
          <div className="container mx-auto px-6">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-slate-900">
                Últimos Ganhadores
              </h2>
              <p className="mt-4 text-lg text-slate-600 max-w-2xl mx-auto">
                A sorte já sorriu para eles. O próximo pode ser você!
              </p>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-6 max-w-6xl mx-auto text-center">
              {ganhadores.map((ganhador, index) => (
                <div key={index} className="bg-white p-5 rounded-xl shadow-md border border-slate-100">
                  <img
                    src="https://placehold.co/100x100/E2E8F0/475569?text=👤"
                    className="w-20 h-20 rounded-full mx-auto mb-3"
                    alt="Foto do Ganhador"
                  />
                  <p className="font-semibold">{ganhador.nome}</p>
                  <p className="text-sm text-slate-500">{ganhador.cidade}, {ganhador.estado}</p>
                  <p className={`text-xs mt-2 p-1 ${ganhador.cor} rounded-full`}>
                    Camisa do {ganhador.time}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Parceiros */}
        <section id="parceiros" className="py-16 bg-slate-100">
          <div className="container mx-auto px-6">
            <h3 className="text-center text-slate-500 font-semibold uppercase tracking-wider">
              Parceiros Oficiais
            </h3>
            <div className="mt-8 flex flex-wrap justify-center items-center gap-x-12 gap-y-6">
              {['FLAMENGO', 'PALMEIRAS', 'CORINTHIANS', 'SÃO PAULO', 'GRÊMIO'].map((parceiro, index) => (
                <p key={index} className="font-bold text-xl text-slate-400">
                  {parceiro}
                </p>
              ))}
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="py-20 md:py-28">
          <div className="container mx-auto px-6 max-w-3xl">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-slate-900">
                Perguntas Frequentes
              </h2>
              <p className="mt-4 text-lg text-slate-600">
                Tire aqui suas principais dúvidas sobre o nosso serviço.
              </p>
            </div>
            <div className="space-y-4">
              {faqData.map((item, index) => (
                <FAQItem
                  key={index}
                  pergunta={item.pergunta}
                  resposta={item.resposta}
                  index={index}
                />
              ))}
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="bg-slate-900 text-white py-16">
        <div className="container mx-auto px-6 text-center text-slate-400">
          <a href="#" className="text-2xl font-bold text-white mb-4 inline-block">
            ⚽ Rifas Oficiais
          </a>
          <p className="max-w-md mx-auto">
            Uma plataforma criada por e para apaixonados por futebol, conectando torcedores, clubes e lojas oficiais.
          </p>
          <div className="mt-8">
            <a href="#" className="hover:text-white">Termos de Serviço</a>
            <span className="mx-2">|</span>
            <a href="#" className="hover:text-white">Política de Privacidade</a>
          </div>
          <p className="text-sm mt-8 text-slate-500">
            &copy; 2025 Rifas Oficiais. Todos os direitos reservados.
          </p>
        </div>
      </footer>

      {/* Modal História da Camisa */}
      {modalAberto && (
        <div
          className="fixed inset-0 bg-black bg-opacity-60 flex items-center justify-center p-4 z-50 transition-opacity duration-300"
          onClick={fecharModal}
        >
          <div
            className="bg-white rounded-2xl shadow-2xl w-full max-w-lg p-6 md:p-8 relative transform transition-transform duration-300"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={fecharModal}
              className="absolute top-4 right-4 text-slate-500 hover:text-slate-800 text-2xl"
            >
              &times;
            </button>
            <h3 className="text-2xl font-bold text-slate-900 mb-4">
              História da Camisa: {timeModal}
            </h3>
            <div className="text-slate-700">
              {carregandoHistoria ? (
                <div className="flex flex-col items-center py-6">
                  <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-emerald-500 mb-4"></div>
                  <p className="text-slate-600">Gerando história...</p>
                </div>
              ) : (
                <p className="text-lg leading-relaxed">{historiaModal}</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;