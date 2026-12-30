"""Which stored sample of a voice stands in front of a line. The cloned voice copies the mood of its sample, so the same feeling comes first, then its family, then the main voice; another language only as a last way, because it brings its accent."""
FAMILY = {**dict.fromkeys('amazed excited happy cheerful surprised curious laughs shouting angry loudly'.split(), 'lively'), **dict.fromkeys('sad worried tired crying sighs'.split(), 'sad'), **dict.fromkeys('whispers whispering softly scared fearful nervous'.split(), 'whisper')}


def choose(have, lang, feeling):
    f = feeling or 'plain'; kind = FAMILY.get(f, 'calm'); near = [k for k, v in FAMILY.items() if v == kind]
    for l in (lang, 'en' if lang == 'bn' else 'bn'):
        for k in [f, kind] + near + ['plain', 'calm', 'serious', 'lively', 'sad', 'whisper']:
            if f'{l}_{k}' in have: return f'{l}_{k}'
