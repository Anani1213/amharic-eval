# Limitations

AmharicEval v0.1 comprises 160 planned tasks in total: 20 public development
tasks and 140 held-out test tasks that are not yet public.

Read this before quoting any number.

- **Tiny sample.** 20 public dev tasks cannot rank models. Confidence
  intervals at this size are very wide; treat dev scores as a
  format/scoring sanity check only.
- **Single author, single region.** Tasks were written by one native speaker
  from Motta, Amhara Region. Dialect, register, and cultural coverage are
  narrow. v1 plans two native reviewers per task plus adjudication, with
  agreement reported.
- **Automatic metrics are weak proxies.** Character n-gram F1 rewards
  surface overlap; a correct paraphrase can score low and a fluent wrong
  answer can score high. Human evaluation is planned but not yet run.
- **No speech, no long context.** v0.1 tests short written tasks only — not
  spoken Amharic, handwriting, or long documents.
- **Proverb coverage is small.** Three dev proverb tasks cannot represent
  Amharic figurative language (ምሳሌያዊ አነጋገሮች). Prior work such as
  ProverbEval covers this more deeply.
- **Not the first benchmark.** EthioNLP, ProverbEval, and EthioBenchmark
  precede this project. AmharicEval's contribution is narrow: fresh
  native-written everyday tasks with open scoring and honest pilot labeling.
- **Contamination risk grows after publication.** Public dev tasks will
  enter training data over time; headline claims must rely on the held-out
  set and rotation.
- **Free-tier model access.** Wave-1 runs are planned on free APIs; exact
  model IDs and limits will be verified on run day and recorded, but
  providers may change models behind an ID.
- **Error taxonomy is preliminary.** Fidel confusion, respect forms,
  Ethiopian calendar/date handling, proverbs, and code-switching are tracked
  categories, but frequencies from a pilot are not population estimates.
