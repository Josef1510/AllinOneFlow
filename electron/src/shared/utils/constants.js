export const POPULAR_LANGS = [
  'English',
  'Spanish',
  'French',
  'German',
  'Italian',
  'Portuguese',
  'Russian',
  'Chinese',
  'Japanese',
  'Korean',
  'Arabic',
  'Hindi',
];

export const POPULAR_ISO = ['en', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'zh', 'ja', 'ko', 'ar', 'hi'];

export const TAGS = [
  '[laughter]',
  '[sigh]',
  '[confirmation-en]',
  '[question-en]',
  '[question-ah]',
  '[question-oh]',
  '[question-ei]',
  '[question-yi]',
  '[surprise-ah]',
  '[surprise-oh]',
  '[surprise-wa]',
  '[surprise-yo]',
  '[dissatisfaction-hnn]',
];

export const CATEGORIES = {
  Gender: ['Auto', 'male', 'female'],
  Age: ['Auto', 'child', 'teenager', 'young adult', 'middle-aged', 'elderly'],
  Pitch: ['Auto', 'very low pitch', 'low pitch', 'moderate pitch', 'high pitch', 'very high pitch'],
  Style: ['Auto', 'whisper'],
  EnglishAccent: [
    'Auto',
    'american accent',
    'british accent',
    'australian accent',
    'canadian accent',
    'indian accent',
    'chinese accent',
    'korean accent',
    'japanese accent',
    'portuguese accent',
    'russian accent',
  ],
  ChineseDialect: [
    'Auto',
    '河南话',
    '陕西话',
    '四川话',
    '贵州话',
    '云南话',
    '桂林话',
    '济南话',
    '石家庄话',
    '甘肃话',
    '宁夏话',
    '青岛话',
    '东北话',
  ],
};

/**
 * Stable ids for the Chinese-dialect tokens. The tokens are model vocabulary
 * and stay as they are; the UI shows a translated `clone.dialect_<id>` label.
 */
export const CHINESE_DIALECT_IDS = {
  河南话: 'henan',
  陕西话: 'shaanxi',
  四川话: 'sichuan',
  贵州话: 'guizhou',
  云南话: 'yunnan',
  桂林话: 'guilin',
  济南话: 'jinan',
  石家庄话: 'shijiazhuang',
  甘肃话: 'gansu',
  宁夏话: 'ningxia',
  青岛话: 'qingdao',
  东北话: 'dongbei',
};

export const PRESETS = [
  {
    id: 'narrator',
    name: 'Authoritative',
    tags: '',
    attrs: {
      Gender: 'male',
      Age: 'middle-aged',
      Pitch: 'low pitch',
      Style: 'Auto',
      EnglishAccent: 'british accent',
      ChineseDialect: 'Auto',
    },
  },
  {
    id: 'excited_child',
    name: 'Excited Child',
    tags: '[laughter] ',
    attrs: {
      Gender: 'Auto',
      Age: 'child',
      Pitch: 'high pitch',
      Style: 'Auto',
      EnglishAccent: 'Auto',
      ChineseDialect: 'Auto',
    },
  },
  {
    id: 'anxious_whisper',
    name: 'Whisper',
    tags: '[question-en] ',
    attrs: {
      Gender: 'Auto',
      Age: 'young adult',
      Pitch: 'Auto',
      Style: 'whisper',
      EnglishAccent: 'Auto',
      ChineseDialect: 'Auto',
    },
  },
  {
    id: 'surprised_woman',
    name: 'Surprised',
    tags: '[surprise-wa] ',
    attrs: {
      Gender: 'female',
      Age: 'young adult',
      Pitch: 'high pitch',
      Style: 'Auto',
      EnglishAccent: 'Auto',
      ChineseDialect: 'Auto',
    },
  },
  {
    id: 'elderly_story',
    name: 'Elder',
    tags: '[sigh] ',
    attrs: {
      Gender: 'male',
      Age: 'elderly',
      Pitch: 'very low pitch',
      Style: 'Auto',
      EnglishAccent: 'Auto',
      ChineseDialect: 'Auto',
    },
  },
  {
    id: 'sichuan',
    name: '四川话',
    tags: '',
    attrs: {
      Gender: 'female',
      Age: 'young adult',
      Pitch: 'moderate pitch',
      Style: 'Auto',
      EnglishAccent: 'Auto',
      ChineseDialect: '四川话',
    },
  },
];

const geminiAttrs = (Gender, Age, Pitch) => ({
  Gender,
  Age,
  Pitch,
  Style: 'Auto',
  EnglishAccent: 'Auto',
  ChineseDialect: 'Auto',
});

/**
 * Gemini-style local voice presets for Voice Design. These are NOT Google's
 * cloud Gemini voices; each name maps to a local design recipe (gender, age,
 * pitch) with the same vibe, so it works offline with the default engine.
 * Names stay untranslated (proper nouns), so they need no locale keys.
 */
export const GEMINI_STYLE_PRESETS = [
  { id: 'gemini_zephyr', name: 'Zephyr · Bright', tags: '', attrs: geminiAttrs('female', 'young adult', 'high pitch') },
  { id: 'gemini_puck', name: 'Puck · Upbeat', tags: '', attrs: geminiAttrs('male', 'young adult', 'high pitch') },
  { id: 'gemini_charon', name: 'Charon · Informative', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'low pitch') },
  { id: 'gemini_kore', name: 'Kore · Firm', tags: '', attrs: geminiAttrs('female', 'middle-aged', 'moderate pitch') },
  { id: 'gemini_fenrir', name: 'Fenrir · Excitable', tags: '', attrs: geminiAttrs('male', 'young adult', 'high pitch') },
  { id: 'gemini_leda', name: 'Leda · Youthful', tags: '', attrs: geminiAttrs('female', 'young adult', 'high pitch') },
  { id: 'gemini_orus', name: 'Orus · Firm', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'low pitch') },
  { id: 'gemini_aoede', name: 'Aoede · Breezy', tags: '', attrs: geminiAttrs('female', 'young adult', 'moderate pitch') },
  { id: 'gemini_callirrhoe', name: 'Callirrhoe · Easy-going', tags: '', attrs: geminiAttrs('female', 'young adult', 'moderate pitch') },
  { id: 'gemini_autonoe', name: 'Autonoe · Bright', tags: '', attrs: geminiAttrs('female', 'young adult', 'high pitch') },
  { id: 'gemini_enceladus', name: 'Enceladus · Breathy', tags: '', attrs: geminiAttrs('male', 'young adult', 'low pitch') },
  { id: 'gemini_iapetus', name: 'Iapetus · Clear', tags: '', attrs: geminiAttrs('male', 'young adult', 'moderate pitch') },
  { id: 'gemini_umbriel', name: 'Umbriel · Easy-going', tags: '', attrs: geminiAttrs('male', 'young adult', 'moderate pitch') },
  { id: 'gemini_algieba', name: 'Algieba · Smooth', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'low pitch') },
  { id: 'gemini_despina', name: 'Despina · Smooth', tags: '', attrs: geminiAttrs('female', 'young adult', 'moderate pitch') },
  { id: 'gemini_erinome', name: 'Erinome · Clear', tags: '', attrs: geminiAttrs('female', 'young adult', 'moderate pitch') },
  { id: 'gemini_algenib', name: 'Algenib · Gravelly', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'very low pitch') },
  { id: 'gemini_rasalgethi', name: 'Rasalgethi · Informative', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'low pitch') },
  { id: 'gemini_laomedeia', name: 'Laomedeia · Upbeat', tags: '', attrs: geminiAttrs('female', 'young adult', 'high pitch') },
  { id: 'gemini_achernar', name: 'Achernar · Soft', tags: '', attrs: geminiAttrs('female', 'young adult', 'low pitch') },
  { id: 'gemini_alnilam', name: 'Alnilam · Firm', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'moderate pitch') },
  { id: 'gemini_schedar', name: 'Schedar · Even', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'moderate pitch') },
  { id: 'gemini_gacrux', name: 'Gacrux · Mature', tags: '', attrs: geminiAttrs('female', 'middle-aged', 'low pitch') },
  { id: 'gemini_pulcherrima', name: 'Pulcherrima · Forward', tags: '', attrs: geminiAttrs('female', 'young adult', 'high pitch') },
  { id: 'gemini_achird', name: 'Achird · Friendly', tags: '', attrs: geminiAttrs('male', 'young adult', 'moderate pitch') },
  { id: 'gemini_zubenelgenubi', name: 'Zubenelgenubi · Casual', tags: '', attrs: geminiAttrs('male', 'young adult', 'moderate pitch') },
  { id: 'gemini_vindemiatrix', name: 'Vindemiatrix · Gentle', tags: '', attrs: geminiAttrs('female', 'young adult', 'low pitch') },
  { id: 'gemini_sadachbia', name: 'Sadachbia · Lively', tags: '', attrs: geminiAttrs('male', 'young adult', 'high pitch') },
  { id: 'gemini_sadaltager', name: 'Sadaltager · Knowledgeable', tags: '', attrs: geminiAttrs('male', 'middle-aged', 'moderate pitch') },
  { id: 'gemini_sulafat', name: 'Sulafat · Warm', tags: '', attrs: geminiAttrs('female', 'middle-aged', 'low pitch') },
];

export const CLONE_MAX_SECONDS = 15;
