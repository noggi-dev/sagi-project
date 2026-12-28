# Segurança e privacidade

## Relato de vulnerabilidades

Não abra issue pública com credencial, dado pessoal ou detalhe explorável. Até haver canal privado de segurança publicado, contate mantenedores por canal privado previamente confirmado. Não há endereço de segurança dedicado configurado neste repositório; não presuma que issue pública seja confidencial.

Inclua versão/commit afetado, impacto, passos mínimos de reprodução sem dados reais e mitigação possível. Aguarde resposta antes de divulgar detalhes.

## Proteção de dados

Nunca versione chaves, tokens, arquivos de credenciais, identificadores de dispositivos, dados pessoais, gravações, capturas privadas ou bancos locais. Configure segredos somente no ambiente local e não os cole em chat, logs ou terminal compartilhado. Reconhecimento de voz do navegador pode processar áudio fora do dispositivo.

Não habilite cobrança, migração automática de provedor ou acesso remoto sem autorização. Mantenha servidor e ADB sem exposição pública; não use root. Revise arquivos e `git diff --cached` antes de cada commit.

## Escopo e limitações

Projeto em estágio 0.x; não há promessa de suporte de segurança nem auditoria independente. Testes automatizados são simulados e não garantem proteção em dispositivo real. Publique limitações conhecidas e correções no changelog.

## Presença na rede privada

A escuta TLS do notebook é opcional, limitada a um IPv4 privado selecionado e à porta TCP 8787. Não é o servidor do homelab. Evite redes compartilhadas, redes de convidados e VPNs não confiáveis. Compare os nove dígitos em ambas as telas e recuse pedidos inesperados. Nunca encaminhe essa porta à internet. A comparação humana inicial é obrigatória; não há autoridade de certificação externa nem auditoria independente do protocolo. Um cliente na mesma rede pode tentar ocupar a única conexão disponível. Desconecte localmente em caso de suspeita. Veja [arquitetura, revogação e limites](docs/linux.md) e [privacidade](docs/privacy.md).

## Assistente pessoal

Notas e atividades usam `memoria.sqlite3` privado separado das métricas; exportações JSON contêm dados pessoais. Não há sincronização com o notebook. Conversas só viram notas após revisão explícita. Reconhecimento pode enviar áudio a terceiros mesmo offline; síntese exige voz pt-BR local declarada pelo navegador. Cancelar revisão descarta a transcrição. A confirmação de gratuidade não bloqueia faturamento na conta. OpenAI API permanece bloqueada; nenhuma troca externa ocorre automaticamente.

A descoberta UDP é opcional, não autentica candidatos e não substitui comparação TLS. Ferramentas exigem consentimento único por alvo e escopo, com expiração de 30 s; apenas exemplo sintético e rascunho da janela são permitidos. Não há shell nem controle geral de outros aplicativos. Consulte [operação e reversão](docs/assistente.md) antes de atualizar uma instalação com dados.
