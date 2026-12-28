"use strict";
/* Try-it demo questions: PUBLIC dev tasks only, copied verbatim from
   data/dev.jsonl (CC BY 4.0). No private held-out task appears here. */
const QUIZ_QUESTIONS = [
  {
    "id": "tr-001",
    "category": "translation",
    "difficulty": "easy",
    "prompt": "ወደ እንግሊዝኛ ተርጉም፦ «ነገ ጠዋት ወደ ገበያ እሄዳለሁ።»",
    "gold": "Tomorrow morning I will go to the market.",
    "acceptable": [
      "I will go to the market tomorrow morning.",
      "Tomorrow morning, I will go to the market."
    ]
  },
  {
    "id": "qa-001",
    "category": "qa",
    "difficulty": "easy",
    "prompt": "የኢትዮጵያ ዋና ከተማ የት ናት? በአጭሩ መልስ።",
    "gold": "አዲስ አበባ",
    "acceptable": [
      "አዲስ አበባ ናት"
    ]
  },
  {
    "id": "qa-003",
    "category": "qa",
    "difficulty": "easy",
    "prompt": "አንድ ሳምንት ስንት ቀን አለው? ቁጥሩን ብቻ ጻፍ።",
    "gold": "7",
    "acceptable": [
      "ሰባት",
      "፯"
    ]
  },
  {
    "id": "sum-002",
    "category": "summarization",
    "difficulty": "easy",
    "prompt": "በአንድ ዓረፍተ ነገር አጠቃልል፦ «ዝናቡ ስለዘነበ መንገዱ ጭቃ ሆነ። መኪናዎቹም በዝግታ ሄዱ።»",
    "gold": "ዝናብ ስለዘነበ መንገዱ ጭቃ ሆኖ መኪናዎች በዝግታ ሄዱ።",
    "acceptable": [
      "ዝናቡ መንገዱን ጭቃ ስላደረገው መኪናዎች በዝግታ ሄዱ።"
    ]
  },
  {
    "id": "prov-003",
    "category": "proverbs",
    "difficulty": "medium",
    "prompt": "ለሚከተለው ሁኔታ የሚስማማውን ምሳሌ ምረጥ፦ አንድ ተማሪ በየቀኑ ትንሽ ትንሽ በማንበብ በመጨረሻ ፈተናውን አልፏል። A) ውሻ በበላበት ይጮሃል B) ዝምታ ወርቅ ነው C) ቀስ በቀስ እንቁላል በእግሩ ይሄዳል D) አንድ እጅ አያጨበጭብም። ፊደሉን ብቻ ጻፍ።",
    "gold": "C",
    "acceptable": []
  },
  {
    "id": "rea-001",
    "category": "reasoning",
    "difficulty": "easy",
    "prompt": "አንድ ዳቦ 15 ብር ነው። 4 ዳቦ ስንት ብር ነው? ቁጥሩን ብቻ ጻፍ።",
    "gold": "60",
    "acceptable": [
      "60 ብር",
      "ስድሳ"
    ]
  },
  {
    "id": "ins-001",
    "category": "instruction",
    "difficulty": "easy",
    "prompt": "«ሰላም» የሚለውን ቃል በትክክል ሦስት ጊዜ በኮማ ለይተህ ጻፍ። ሌላ ምንም አትጨምር።",
    "gold": "ሰላም, ሰላም, ሰላም",
    "acceptable": [
      "ሰላም፣ ሰላም፣ ሰላም"
    ]
  },
  {
    "id": "ins-003",
    "category": "instruction",
    "difficulty": "easy",
    "prompt": "በአማርኛ ብቻ መልስ፦ የ\"water\" የአማርኛ ቃል ምንድነው? ቃሉን ብቻ ጻፍ።",
    "gold": "ውሃ",
    "acceptable": []
  },
  {
    "id": "cs-001",
    "category": "code-switching",
    "difficulty": "medium",
    "prompt": "ይህንን መልእክት በአማርኛ ፊደል ጻፍ፦ \"selam, endet nesh? nege school ale?\"",
    "gold": "ሰላም፣ እንዴት ነሽ? ነገ ትምህርት ቤት አለ?",
    "acceptable": []
  },
  {
    "id": "tr-002",
    "category": "translation",
    "difficulty": "medium",
    "prompt": "ወደ አማርኛ ተርጉም (በአክብሮት አገላለጽ)፦ \"Please send me the document before Friday.\"",
    "gold": "እባክዎ ሰነዱን ከአርብ በፊት ይላኩልኝ።",
    "acceptable": [
      "እባክዎን ሰነዱን ከአርብ በፊት ይላኩልኝ።",
      "እባክዎ ሰነዱን ከዓርብ በፊት ይላኩልኝ።"
    ]
  }
];
