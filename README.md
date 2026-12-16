# Áudios do dia

Player pessoal do Diego (podcast "IA e mundo", devocional e Advento), em GitHub Pages. Só por link: `noindex`, sem sitemap, não divulgue. Os áudios com louvor são uso pessoal.

- **Página:** https://deoliveiradiego.github.io/audios-do-dia/ (abre o `dia.json`). Um dia anterior: `?d=AAAA-MM-DD` (lê `dias/AAAA-MM-DD.json`).
- **Mídia:** Cloudflare R2, bucket `audios-do-dia`, URL pública `https://pub-1d2e2752c8184bfba6214e27e9463201.r2.dev/`. Chaves por data, sem sobrescrever outros dias:
  - `AAAA-MM-DD/podcast.mp3`, `podcast-horizontal.mp4`, `podcast-vertical.mp4`
  - `AAAA-MM-DD/devocional.mp3`, `devocional-horizontal.mp4`, `devocional-vertical.mp4`
  - `AAAA-MM-DD/advento.mp3`, `advento-horizontal.mp4`, `advento-vertical.mp4` (só de 29/11 a 25/12)
  - `guias/advento-guia*.{mp3,mp4}`: os dois guias do Advento, fixos.
- **Credenciais do R2:** `~/.claude/secrets/deoliveiratech.env` (`R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`), as mesmas do `advento-2026`. Nunca no repo.

## Publicar o dia (2 a 3 min)

Antes, no `.podcast/` do Brain, o dia precisa ter:

| Áudio | Arquivos | Título e subtítulo |
|---|---|---|
| Podcast | `episodios/ia-e-mundo-D.mp3`, `-leve.mp4`, `-vertical-leve.mp4` | `roteiros/ia-e-mundo-D.meta.json` |
| Devocional | `episodios/devocional-D.mp3`, `-leve.mp4`, `-vertical-leve.mp4` | `roteiros/devocional-D.meta.json` (com `tipo`) |
| Advento | `audios-do-dia/advento-D.mp3`, `-video.mp4`, `-vertical.mp4` | `roteiros/advento/advento-D.meta.json` (`titulo` = antífona, `sub`) |

Sem a cópia leve, o script usa o vídeo cheio (1080p). Faltou um áudio do dia (domingo, por exemplo): ele avisa e publica o resto.

```bash
cd ~/Documentos/projects/audios-do-dia
python3 -I scripts/publica_dia.py 2026-12-16
```

O script sobe para o R2 o que mudou (compara o sha256), grava `dia.json` e `dias/D.json`, faz commit e push. O Pages atualiza em cerca de 1 min. Confira com `curl -s https://deoliveiradiego.github.io/audios-do-dia/dia.json | head`.

- **Sábado:** entra também o Advento de domingo, se já estiver pronto (a automação não roda no domingo).
- **Republicar um dia antigo** não tira o de hoje do ar: o `dia.json` só avança.
- `--sem-push` grava e faz commit sem push; `--sem-upload` só monta o JSON, para testar.

## Como a página funciona

O visual e o comportamento são os do player antigo do artifact: vertical no celular em pé ou janela estreita, horizontal no computador (o botão de formato fica salvo no aparelho), botões grandes de −15/+30, velocidade, posição salva por áudio, um áudio emenda no seguinte, e o link "Dias anteriores" do Advento. O R2 aceita Range, então pular funciona direto, sem baixar o arquivo inteiro.

Teste local: `python3 -m http.server 48760 --bind 127.0.0.1` e abra http://127.0.0.1:48760/.
