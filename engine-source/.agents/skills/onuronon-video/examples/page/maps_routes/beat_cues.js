(function(g){
  const DATA = {"duration": 16.925, "cues": {"greenwich": {"phrase": "Greenwich", "start": 3.987, "end": 4.673, "duration": 0.686}, "sobral": {"phrase": "Sobral", "start": 7.454, "end": 7.887, "duration": 0.433}, "principe": {"phrase": "Principe", "start": 10.484, "end": 11.061, "duration": 0.577}, "totality": {"phrase": "totality", "start": 13.012, "end": 13.591, "duration": 0.579}, "einstein": {"phrase": "Einstein", "start": 15.983, "end": 16.563, "duration": 0.58}}, "words": [{"w": "in", "t": 0.1, "e": 0.252}, {"w": "march", "t": 0.252, "e": 0.634}, {"w": "1919", "t": 0.634, "e": 0.938}, {"w": "two", "t": 0.938, "e": 1.167}, {"w": "british", "t": 1.167, "e": 1.701}, {"w": "astronomy", "t": 1.701, "e": 2.387}, {"w": "expeditions", "t": 2.387, "e": 3.225}, {"w": "sailed", "t": 3.225, "e": 3.682}, {"w": "from", "t": 3.682, "e": 3.987}, {"w": "greenwich", "t": 3.987, "e": 4.673}, {"w": "across", "t": 4.673, "e": 5.13}, {"w": "the", "t": 5.13, "e": 5.359}, {"w": "atlantic", "t": 5.359, "e": 5.969}, {"w": "ocean", "t": 5.969, "e": 6.35}, {"w": "one", "t": 6.3, "e": 6.516}, {"w": "team", "t": 6.516, "e": 6.805}, {"w": "headed", "t": 6.805, "e": 7.238}, {"w": "for", "t": 7.238, "e": 7.454}, {"w": "sobral", "t": 7.454, "e": 7.887}, {"w": "in", "t": 7.887, "e": 8.031}, {"w": "brazil", "t": 8.031, "e": 8.464}, {"w": "while", "t": 8.464, "e": 8.825}, {"w": "arthur", "t": 8.825, "e": 9.258}, {"w": "eddington", "t": 9.258, "e": 9.907}, {"w": "sailed", "t": 9.907, "e": 10.34}, {"w": "to", "t": 10.34, "e": 10.484}, {"w": "principe", "t": 10.484, "e": 11.061}, {"w": "island", "t": 11.061, "e": 11.494}, {"w": "off", "t": 11.494, "e": 11.711}, {"w": "west", "t": 11.711, "e": 11.999}, {"w": "africa", "t": 11.999, "e": 12.432}, {"w": "under", "t": 12.432, "e": 12.794}, {"w": "may", "t": 12.794, "e": 13.012}, {"w": "totality", "t": 13.012, "e": 13.591}, {"w": "their", "t": 13.591, "e": 13.954}, {"w": "real", "t": 13.954, "e": 14.244}, {"w": "eclipse", "t": 14.244, "e": 14.751}, {"w": "photographs", "t": 14.751, "e": 15.548}, {"w": "proved", "t": 15.548, "e": 15.983}, {"w": "einstein", "t": 15.983, "e": 16.563}, {"w": "right", "t": 16.563, "e": 16.925}]};
  function at(keyOrWord, fallback) {
    if (DATA.cues && DATA.cues[keyOrWord]) return DATA.cues[keyOrWord].start;
    const q = String(keyOrWord).toLowerCase().replace(/[^\p{L}\p{N}\p{M}']/gu, '');
    const hit = DATA.words.find(x => x.w === q || x.w.startsWith(q));
    return hit ? hit.t : (fallback !== undefined ? fallback : 0);
  }
  function span(keyOrWord, fbDur) {
    if (DATA.cues && DATA.cues[keyOrWord]) return DATA.cues[keyOrWord];
    const t = at(keyOrWord, 0);
    return { start: t, end: t + (fbDur || 0.8), duration: fbDur || 0.8 };
  }
  g.ONURONON_CUES = { data: DATA, duration: DATA.duration, at, span };
})(typeof window !== 'undefined' ? window : globalThis);
