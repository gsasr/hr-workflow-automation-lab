# Auditoria pública e diferenciação

Consulta em 10/12/2026. Os quatro repositórios de referência e os repositórios da vitrine e do perfil responderam publicamente. A URL da vitrine teve falha no leitor web desta sessão, embora seu repositório estivesse acessível. A análise da ValoraLab ficou restrita à descrição institucional pública.

| Referência pública | Capacidade já demonstrada ou descrita | Incremento nesta fase |
| --- | --- | --- |
| [HR Onboarding Agent](https://github.com/gsasr/hr-onboarding-agent) | Orientação e validação com políticas fictícias, com integração CrewAI opcional | Preparação operacional com dependências entre cinco equipes, efeitos persistidos, prazos e recuperação |
| [Voice Intake Lab](https://github.com/gsasr/voice-intake-lab) | Voz, transcrição, extração estruturada e confirmação humana | Solicitações estruturadas, filas operacionais, decisões auditáveis e retomada após falha |
| [People Analytics AI Copilot](https://github.com/gsasr/people-analytics-ai-copilot) | Consultas executivas e métricas de pessoas com dados sintéticos, conforme o perfil público | Métricas calculadas a partir do histórico das transições e tentativas da própria operação |
| [Workforce Planning Forecasting Lab](https://github.com/gsasr/workforce-planning-forecasting-lab) | Planejamento e previsão de força de trabalho | Execução transacional de rotinas, com tratamento de duplicidades e estados entre sistemas |
| [ValoraLab](https://valoralab.com.br/) | A descrição pública menciona orquestração consultiva, diagnóstico e revisão humana | Protótipo pessoal reproduzível com APIs e políticas sintéticas. A descrição pública não permite comparar implementações internas |

As lacunas observadas orientam três casos. Movimentações demonstram decisão humana antes de aplicar um efeito. Admissões demonstram dependências e fechamento após a confirmação de todas as equipes. RH Service Desk demonstra triagem, revisão de exceções e filas por serviço.

Na [vitrine central](https://github.com/gsasr/gsasr.github.io), a posição recomendada é imediatamente após o Workforce Lab, preservando a ordem relativa existente. A execução operacional complementa o planejamento executivo. A posição depende da validação das evidências e da demonstração publicada. A entrada no [perfil público](https://github.com/gsasr/gsasr) segue o formato bilíngue existente.

## Decisão sobre n8n

Foi selecionado n8n Community Edition 2.50.9 via npm, com Node.js 24.12.0 e dados locais isolados no workspace. O manifesto da versão exige Node 24 ou posterior. O Docker Compose estava instalado, mas o daemon do Docker Desktop estava indisponível nesta sessão. A linha estável v3 usa instalação Docker e não é publicada via npm. A instalação direta é a opção reproduzível para esta máquina em particular. [Instalação npm](https://docs.n8n.io/hosting/installation/npm/) · [Instalação Docker](https://docs.n8n.io/hosting/installation/docker/) · [Anúncio da v3](https://blog.n8n.io/n8n-v3-is-here/)

A Sustainable Use License permite uso pessoal, não comercial ou interno nas condições publicadas. O desenho usa n8n localmente em um experimento pessoal. A distribuição planejada contém código autoral, configurações de workflows e evidências sintéticas. A página pública executa suas próprias regras no navegador, e a instância n8n fica em loopback. [Licença da versão selecionada](https://github.com/n8n-io/n8n/blob/n8n%402.50.9/LICENSE.md)

A suíte configura `N8N_USE_WORKFLOW_PUBLICATION_SERVICE=false` para registrar os webhooks importados com o mecanismo de ativação da linha 2.x. A autorização é verificada em cada endpoint antes do teste. Todos os fluxos usam somente Webhook, HTTP Request, IF e No Operation. O laboratório não precisa de executor de código.
