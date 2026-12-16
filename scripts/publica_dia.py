#!/usr/bin/env python3
# Publica os áudios de um dia no player: sobe as cópias leves para o R2 (bucket audios-do-dia, chaves por data),
# grava dia.json e dias/<AAAA-MM-DD>.json e faz commit + push (o GitHub Pages atualiza em ~1 min).
# uso: python3 -I scripts/publica_dia.py <AAAA-MM-DD> [--sem-push] [--sem-upload]
# Lê de ~/Documentos/projects/Brain/Diego/Podcast/.podcast (ou PODCAST_DIR):
#   podcast:    episodios/ia-e-mundo-D.mp3, -leve.mp4, -vertical-leve.mp4 e roteiros/ia-e-mundo-D.meta.json
#   devocional: episodios/devocional-D.mp3, -leve.mp4, -vertical-leve.mp4 e roteiros/devocional-D.meta.json
#   Advento:    audios-do-dia/advento-D.mp3, -video.mp4, -vertical.mp4 e roteiros/advento/advento-D.meta.json
# Credenciais do R2: ~/.claude/secrets/deoliveiratech.env (R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY), nunca no repo.
import datetime as dt, hashlib, json, os, subprocess, sys

BUCKET = 'audios-do-dia'
BASE = 'https://pub-1d2e2752c8184bfba6214e27e9463201.r2.dev/'
HOME = os.path.expanduser('~')
POD = os.environ.get('PODCAST_DIR', os.path.join(HOME, 'Documentos/projects/Brain/Diego/Podcast/.podcast'))
ENVF = os.environ.get('PUBLICA_ENV', os.path.join(HOME, '.claude/secrets/deoliveiratech.env'))
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADV_INI, ADV_FIM = dt.date(2026, 11, 29), dt.date(2026, 12, 25)
SEMANA = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
GUIAS = [  # ficam fixos em guias/<id>/ no R2 durante o Advento
    {'id': 'advento-guia-membros', 'botao': 'Para os membros', 'tipo': 'Advento · Versão para os membros', 'titulo': 'O Guia de Oração do Advento (para a igreja)',
     'sub': 'Versão institucional da apresentação, para mostrar ao Pr. Guilherme e enviar aos membros: o guia, a liturgia diária e a proposta dos áudios, sem a nossa rotina.'},
    {'id': 'advento-guia', 'botao': 'Como funciona', 'tipo': 'Advento · Como vai funcionar', 'titulo': 'O Guia de Oração do Advento',
     'sub': 'O que é o Advento, como o guia funciona (liturgia diária, antífonas, catecismo e exame semanal) e a nossa dinâmica de um episódio por dia até o Natal.'},
]
TIPOS = {'.mp3': 'audio/mpeg', '.mp4': 'video/mp4'}


def p(*a): return os.path.join(POD, *a)


def primeiro(*cands):
    return next((c for c in cands if os.path.isfile(c)), None)


def le_meta(caminho):
    if not os.path.isfile(caminho): return None
    return json.load(open(caminho, encoding='utf-8'))


def env_r2():
    e = dict(os.environ)
    for linha in open(ENVF, encoding='utf-8'):
        linha = linha.strip()
        if linha and not linha.startswith('#') and '=' in linha:
            k, v = linha.split('=', 1); e[k.removeprefix('export ').strip()] = v.strip().strip('"\'')
    e.update(AWS_ACCESS_KEY_ID=e['R2_ACCESS_KEY_ID'], AWS_SECRET_ACCESS_KEY=e['R2_SECRET_ACCESS_KEY'], AWS_DEFAULT_REGION='auto')
    return e


def sobe(local, chave, env, sem_upload):
    h = hashlib.sha256(open(local, 'rb').read()).hexdigest()
    mb = os.path.getsize(local) / 1e6
    if sem_upload: print(f'  (sem upload) {chave} {mb:.1f} MB'); return
    ep = ['--endpoint-url', env['R2_ENDPOINT']]
    r = subprocess.run(['aws', 's3api', 'head-object', '--bucket', BUCKET, '--key', chave] + ep, env=env, capture_output=True, text=True)
    if r.returncode == 0 and json.loads(r.stdout).get('Metadata', {}).get('sha256') == h:
        print(f'  = {chave} (já está no R2)'); return
    subprocess.run(['aws', 's3', 'cp', local, f's3://{BUCKET}/{chave}', '--only-show-errors', '--content-type', TIPOS[os.path.splitext(local)[1]],
                    '--cache-control', 'public, max-age=3600', '--metadata', f'sha256={h}'] + ep, env=env, check=True)
    print(f'  ↑ {chave} {mb:.1f} MB')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1: sys.exit(__doc__ or 'uso: publica_dia.py AAAA-MM-DD [--sem-push] [--sem-upload]')
    D = args[0]; dia = dt.date.fromisoformat(D)
    sem_push, sem_upload = '--sem-push' in sys.argv, '--sem-upload' in sys.argv
    env = None if sem_upload else env_r2()
    up = []  # (arquivo local, chave no R2)
    aviso = []

    def midia(nome, a, h, v, pasta):
        ks = {}
        for campo, arq, ext in (('src', a, '.mp3'), ('h', h, '-horizontal.mp4'), ('v', v, '-vertical.mp4')):
            if arq: k = f'{pasta}/{nome}{ext}'; up.append((arq, k)); ks[campo] = k
            elif campo != 'src': aviso.append(f'{pasta}/{nome}: sem vídeo {"horizontal" if campo == "h" else "vertical"}')
        return ks

    audios, videos, advento = [], [], []
    # Devocional
    m = le_meta(p('roteiros', f'devocional-{D}.meta.json'))
    a = primeiro(p('episodios', f'devocional-{D}.mp3'))
    if a and m:
        ks = midia('devocional', a, primeiro(p('episodios', f'devocional-{D}-leve.mp4'), p('episodios', f'devocional-{D}.mp4')),
                   primeiro(p('episodios', f'devocional-{D}-vertical-leve.mp4'), p('episodios', f'devocional-{D}-vertical.mp4')), D)
        tipo = m.get('tipo', 'Devocional')
        audios.append({'id': 'devocional', 'tipo': tipo, 'titulo': m['titulo'], 'sub': m.get('sub', ''), 'src': ks['src']})
        culto = 'da manhã' if 'Alpha' in tipo else 'da noite' if 'Tamboré' in tipo else ''
        if 'h' in ks or 'v' in ks:
            videos.append({'id': 'devocional', 'rotulo': 'Devocional em vídeo', 'tipo': 'Vídeo · devocional completo', 'titulo': m['titulo'],
                           'desc': f'Com os louvores e a pregação do culto {culto}. Versículos, falas do pregador e oração acendem conforme são lidos.'.replace('culto .', 'culto.'),
                           'h': ks.get('h'), 'v': ks.get('v')})
    else: aviso.append('sem devocional (mp3 ou .meta.json faltando)')
    # Podcast
    m = le_meta(p('roteiros', f'ia-e-mundo-{D}.meta.json'))
    a = primeiro(p('episodios', f'ia-e-mundo-{D}.mp3'))
    if a and m:
        ks = midia('podcast', a, primeiro(p('episodios', f'ia-e-mundo-{D}-leve.mp4'), p('episodios', f'ia-e-mundo-{D}.mp4')),
                   primeiro(p('episodios', f'ia-e-mundo-{D}-vertical-leve.mp4'), p('episodios', f'ia-e-mundo-{D}-vertical.mp4')), D)
        audios.append({'id': 'podcast', 'tipo': m.get('tipo', 'Podcast · IA, política e mundo'), 'titulo': m['titulo'], 'sub': m.get('sub', ''), 'src': ks['src']})
        if 'h' in ks or 'v' in ks:
            videos.append({'id': 'podcast', 'rotulo': 'Podcast em vídeo', 'tipo': 'Vídeo · podcast completo', 'titulo': m['titulo'],
                           'desc': 'Os números, as empresas e as pessoas citadas aparecem na tela conforme a conversa anda, com o nome de quem está falando no canto.',
                           'h': ks.get('h'), 'v': ks.get('v')})
    else: aviso.append('sem podcast (mp3 ou .meta.json faltando)')
    # Advento: os dois guias + o do dia (no sábado, também o de domingo, porque a automação não roda no domingo)
    if ADV_INI <= dia <= ADV_FIM:
        for g in GUIAS:
            n = g['id']; A = p('audios-do-dia')
            ks = midia(n, primeiro(os.path.join(A, n + '.mp3')), primeiro(os.path.join(A, n + '-video.mp4')), primeiro(os.path.join(A, n + '-vertical.mp4')), 'guias')
            if 'src' in ks: advento.append(dict(g, **ks))
        dias = [dia] + ([dia + dt.timedelta(1)] if dia.weekday() == 5 and dia + dt.timedelta(1) <= ADV_FIM else [])
        for x in dias:
            X = x.isoformat(); n = f'advento-{X}'
            a = primeiro(p('audios-do-dia', n + '.mp3'), p('episodios', 'advento', n + '.mp3'))
            m = le_meta(p('roteiros', 'advento', n + '.meta.json'))
            if not a: aviso.append(f'sem {n}.mp3'); continue
            if not m: sys.exit(f'falta roteiros/advento/{n}.meta.json com "titulo" (antífona) e "sub" (o que o dia lê); veja o README')
            ks = midia('advento', a, primeiro(p('audios-do-dia', n + '-video.mp4'), p('episodios', 'advento', n + '.mp4')),
                       primeiro(p('audios-do-dia', n + '-vertical.mp4'), p('episodios', 'advento', n + '-vertical.mp4')), X)
            num = (x - ADV_INI).days + 1
            advento.append(dict({'id': n, 'botao': m['titulo'], 'tipo': f'Advento · Dia {num} · {SEMANA[x.weekday()]}, {x:%d/%m}',
                                 'titulo': m['titulo'], 'sub': m.get('sub', '')}, **ks))
        dia_adv = [x for x in advento if not x['id'].startswith('advento-guia')]
        if any('h' in x for x in advento):
            ult = dia_adv[-1] if dia_adv else advento[-1]
            videos.append({'id': 'advento', 'adv': True, 'rotulo': 'Advento em vídeo', 'tipo': 'Vídeo · Advento', 'titulo': ult['titulo'],
                           'desc': 'Salmo, leitura, antífona e orações acendem conforme são lidos, na identidade da IPALPHA com as ilustrações do guia.'})
    if not audios and not advento: sys.exit(f'nada para publicar em {D}: ' + '; '.join(aviso))

    print(f'R2 s3://{BUCKET}/ ({len(up)} arquivos):')
    for local, chave in up: sobe(local, chave, env, sem_upload)
    J = {'data': f'{SEMANA[dia.weekday()]}, {dia.day} de {MESES[dia.month - 1]}', 'chave': D, 'base': BASE,
         'publicado': dt.datetime.now().astimezone().isoformat(timespec='seconds'), 'videos': videos, 'audios': audios, 'advento': advento}
    txt = json.dumps(J, ensure_ascii=False, indent=1) + '\n'
    os.makedirs(os.path.join(RAIZ, 'dias'), exist_ok=True)
    open(os.path.join(RAIZ, 'dias', D + '.json'), 'w', encoding='utf-8').write(txt)
    # dia.json é o que a página abre: só avança (republicar um dia antigo não tira o de hoje do ar)
    atual = le_meta(os.path.join(RAIZ, 'dia.json'))
    if not atual or atual.get('chave', '') <= D: open(os.path.join(RAIZ, 'dia.json'), 'w', encoding='utf-8').write(txt)
    else: print(f'dia.json fica em {atual["chave"]}; {D} só em dias/{D}.json (?d={D})')
    for w in aviso: print('aviso:', w)
    g = lambda *c: subprocess.run(['git', '-C', RAIZ] + list(c), check=True)
    g('add', 'dia.json', f'dias/{D}.json')
    if subprocess.run(['git', '-C', RAIZ, 'diff', '--cached', '--quiet']).returncode == 0: print('nada mudou no JSON'); return
    g('commit', '-q', '-m', f'feat: áudios de {D}')
    if not sem_push: g('push', '-q'); print('push feito; o Pages atualiza em ~1 min: https://deoliveiradiego.github.io/audios-do-dia/')


if __name__ == '__main__':
    main()
