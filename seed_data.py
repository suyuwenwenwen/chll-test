#!/usr/bin/env python3
"""Seed the questions table with sample data for the CHLL diagnosis system.

Question types:
  pinyin_to_char   — show pinyin, type characters
  listen_and_type  — play audio, recall pinyin, type characters
  meaning_to_char  — show meaning text (i18n), recall word + pinyin, type
  error_correction — show sentence with wrong char, type correct chars
"""

import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

# ── Helper: standard prompt for each type ──────────────────────
PROMPTS_PINYIN = {
    "zh": "请根据拼音输入正确的汉字：",
    "en": "Type the correct characters for the pinyin:",
    "vi": "Vui lòng nhập chữ Hán đúng theo phiên âm:",
    "ja": "ピンインに従って正しい漢字を入力してください：",
    "ko": "병음에 따라 올바른 한자를 입력하세요：",
}
PROMPTS_LISTEN = {
    "zh": "请听音频，输入对应的汉字：",
    "en": "Listen to the audio and type the characters:",
    "vi": "Nghe âm thanh và nhập chữ Hán tương ứng:",
    "ja": "音声を聞いて、対応する漢字を入力してください：",
    "ko": "오디오를 듣고 해당 한자를 입력하세요：",
}
PROMPTS_MEANING = {
    "zh": "请根据释义，输入对应的汉字：",
    "en": "Read the definition and type the characters:",
    "vi": "Đọc định nghĩa và nhập chữ Hán tương ứng:",
    "ja": "意味を読んで、対応する漢字を入力してください：",
    "ko": "뜻을 읽고 해당 한자를 입력하세요：",
}
PROMPTS_CORRECT = {
    "zh": "句子中有一个错别字，请输入正确的汉字：",
    "en": "Find the wrong character and type the correct one:",
    "vi": "Tìm chữ sai trong câu và nhập chữ đúng:",
    "ja": "文中の誤字を見つけて、正しい漢字を入力してください：",
    "ko": "문장에서 잘못된 글자를 찾아 올바른 한자를 입력하세요：",
}

QUESTIONS = [
    # ================================================================
    #  Type 1: pinyin_to_char — 看拼音打字
    # ================================================================
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "kāng kǎi",
        "target_word": "慷慨",
        "char_count": 2,
        "pinyin_map": {
            "kang": [
                {"char": "慷", "is_target": True,  "distractor_type": None},
                {"char": "康", "is_target": False, "distractor_type": "homophone"},
                {"char": "扛", "is_target": False, "distractor_type": "homophone"},
                {"char": "亢", "is_target": False, "distractor_type": "homophone"},
            ],
            "kai": [
                {"char": "慨", "is_target": True,  "distractor_type": None},
                {"char": "凯", "is_target": False, "distractor_type": "homophone"},
                {"char": "楷", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "开", "is_target": False, "distractor_type": "homophone"},
            ],
            "kangkai": [
                {"char": "慷慨", "is_target": True,  "distractor_type": None},
                {"char": "康凯", "is_target": False, "distractor_type": "homophone"},
                {"char": "慷概", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "忼慨", "is_target": False, "distractor_type": "graphic_similar"},
            ],
        },
        "example_sentence": "他是一个非常____的人，总是帮助别人。",
        "prompts": PROMPTS_PINYIN,
    },
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "ān jìng",
        "target_word": "安静",
        "char_count": 2,
        "pinyin_map": {
            "an": [
                {"char": "安", "is_target": True,  "distractor_type": None},
                {"char": "按", "is_target": False, "distractor_type": "homophone"},
                {"char": "暗", "is_target": False, "distractor_type": "homophone"},
                {"char": "案", "is_target": False, "distractor_type": "homophone"},
            ],
            "jing": [
                {"char": "静", "is_target": True,  "distractor_type": None},
                {"char": "净", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "竞", "is_target": False, "distractor_type": "homophone"},
                {"char": "境", "is_target": False, "distractor_type": "homophone"},
            ],
            "anjing": [
                {"char": "安静", "is_target": True,  "distractor_type": None},
                {"char": "安净", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "按静", "is_target": False, "distractor_type": "homophone"},
                {"char": "暗静", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "example_sentence": "图书馆里很____，大家都在看书。",
        "prompts": PROMPTS_PINYIN,
    },
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "kuài lè",
        "target_word": "快乐",
        "char_count": 2,
        "pinyin_map": {
            "kuai": [
                {"char": "快", "is_target": True,  "distractor_type": None},
                {"char": "块", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "筷", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "会", "is_target": False, "distractor_type": "near_homophone"},
            ],
            "le": [
                {"char": "乐", "is_target": True,  "distractor_type": None},
                {"char": "了", "is_target": False, "distractor_type": "homophone"},
                {"char": "勒", "is_target": False, "distractor_type": "homophone"},
                {"char": "肋", "is_target": False, "distractor_type": "homophone"},
            ],
            "kuaile": [
                {"char": "快乐", "is_target": True,  "distractor_type": None},
                {"char": "快了", "is_target": False, "distractor_type": "homophone"},
                {"char": "块乐", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "会乐", "is_target": False, "distractor_type": "near_homophone"},
            ],
        },
        "example_sentence": "星期天不上学，大家都很____。",
        "prompts": PROMPTS_PINYIN,
    },
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "qīng cǎo",
        "target_word": "青草",
        "char_count": 2,
        "pinyin_map": {
            "qing": [
                {"char": "青", "is_target": True,  "distractor_type": None},
                {"char": "清", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "情", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "请", "is_target": False, "distractor_type": "homophone"},
            ],
            "cao": [
                {"char": "草", "is_target": True,  "distractor_type": None},
                {"char": "操", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "曹", "is_target": False, "distractor_type": "homophone"},
                {"char": "槽", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "qingcao": [
                {"char": "青草", "is_target": True,  "distractor_type": None},
                {"char": "清草", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "青操", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "情草", "is_target": False, "distractor_type": "graphic_similar"},
            ],
        },
        "example_sentence": "春天来了，____都变绿了。",
        "prompts": PROMPTS_PINYIN,
    },
    # ── 单字 ──
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "mā",
        "target_word": "妈",
        "char_count": 1,
        "pinyin_map": {
            "ma": [
                {"char": "妈", "is_target": True,  "distractor_type": None},
                {"char": "马", "is_target": False, "distractor_type": "homophone"},
                {"char": "吗", "is_target": False, "distractor_type": "homophone"},
                {"char": "骂", "is_target": False, "distractor_type": "near_homophone"},
            ],
        },
        "example_sentence": "我的____妈做饭很好吃。",
        "prompts": PROMPTS_PINYIN,
    },
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "míng",
        "target_word": "明",
        "char_count": 1,
        "pinyin_map": {
            "ming": [
                {"char": "明", "is_target": True,  "distractor_type": None},
                {"char": "名", "is_target": False, "distractor_type": "homophone"},
                {"char": "鸣", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "命", "is_target": False, "distractor_type": "near_homophone"},
            ],
        },
        "example_sentence": "今天天气很好，是个____天。",
        "prompts": PROMPTS_PINYIN,
    },
    {
        "question_type": "pinyin_to_char",
        "stimulus_pinyin": "xīng qī",
        "target_word": "星期",
        "char_count": 2,
        "pinyin_map": {
            "xing": [
                {"char": "星", "is_target": True,  "distractor_type": None},
                {"char": "兴", "is_target": False, "distractor_type": "homophone"},
                {"char": "行", "is_target": False, "distractor_type": "homophone"},
                {"char": "形", "is_target": False, "distractor_type": "homophone"},
            ],
            "qi": [
                {"char": "期", "is_target": True,  "distractor_type": None},
                {"char": "七", "is_target": False, "distractor_type": "homophone"},
                {"char": "奇", "is_target": False, "distractor_type": "homophone"},
                {"char": "旗", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "xingqi": [
                {"char": "星期", "is_target": True,  "distractor_type": None},
                {"char": "兴期", "is_target": False, "distractor_type": "homophone"},
                {"char": "星七", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "形期", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "example_sentence": "一个____有七天。",
        "prompts": PROMPTS_PINYIN,
    },

    # ================================================================
    #  Type 2: listen_and_type — 听音打字
    # ================================================================
    {
        "question_type": "listen_and_type",
        "stimulus_pinyin": "shuǐ guǒ",   # 隐藏，供参考
        "target_word": "水果",
        "char_count": 2,
        "pinyin_map": {
            "shui": [
                {"char": "水", "is_target": True,  "distractor_type": None},
                {"char": "谁", "is_target": False, "distractor_type": "homophone"},
                {"char": "睡", "is_target": False, "distractor_type": "near_homophone"},
                {"char": "税", "is_target": False, "distractor_type": "near_homophone"},
            ],
            "guo": [
                {"char": "果", "is_target": True,  "distractor_type": None},
                {"char": "过", "is_target": False, "distractor_type": "homophone"},
                {"char": "国", "is_target": False, "distractor_type": "homophone"},
                {"char": "裹", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "shuiguo": [
                {"char": "水果", "is_target": True,  "distractor_type": None},
                {"char": "水过", "is_target": False, "distractor_type": "homophone"},
                {"char": "谁果", "is_target": False, "distractor_type": "homophone"},
                {"char": "睡果", "is_target": False, "distractor_type": "near_homophone"},
            ],
        },
        "example_sentence": "多吃____对身体好。",
        "audio_url": "",
        "prompts": PROMPTS_LISTEN,
    },
    {
        "question_type": "listen_and_type",
        "stimulus_pinyin": "xué xiào",
        "target_word": "学校",
        "char_count": 2,
        "pinyin_map": {
            "xue": [
                {"char": "学", "is_target": True,  "distractor_type": None},
                {"char": "雪", "is_target": False, "distractor_type": "homophone"},
                {"char": "血", "is_target": False, "distractor_type": "near_homophone"},
                {"char": "穴", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "xiao": [
                {"char": "校", "is_target": True,  "distractor_type": None},
                {"char": "小", "is_target": False, "distractor_type": "homophone"},
                {"char": "笑", "is_target": False, "distractor_type": "homophone"},
                {"char": "效", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "xuexiao": [
                {"char": "学校", "is_target": True,  "distractor_type": None},
                {"char": "学小", "is_target": False, "distractor_type": "homophone"},
                {"char": "雪校", "is_target": False, "distractor_type": "homophone"},
                {"char": "学校", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "example_sentence": "我每天走路去____。",
        "audio_url": "",
        "prompts": PROMPTS_LISTEN,
    },
    {
        "question_type": "listen_and_type",
        "stimulus_pinyin": "diàn nǎo",
        "target_word": "电脑",
        "char_count": 2,
        "pinyin_map": {
            "dian": [
                {"char": "电", "is_target": True,  "distractor_type": None},
                {"char": "点", "is_target": False, "distractor_type": "homophone"},
                {"char": "店", "is_target": False, "distractor_type": "homophone"},
                {"char": "典", "is_target": False, "distractor_type": "homophone"},
            ],
            "nao": [
                {"char": "脑", "is_target": True,  "distractor_type": None},
                {"char": "闹", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "恼", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "挠", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "diannao": [
                {"char": "电脑", "is_target": True,  "distractor_type": None},
                {"char": "点脑", "is_target": False, "distractor_type": "homophone"},
                {"char": "电恼", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "店脑", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "example_sentence": "我用____做作业。",
        "audio_url": "",
        "prompts": PROMPTS_LISTEN,
    },

    # ================================================================
    #  Type 3: meaning_to_char — 看义选字
    # ================================================================
    {
        "question_type": "meaning_to_char",
        "stimulus_pinyin": "huā yuán",   # 隐藏
        "target_word": "花园",
        "char_count": 2,
        "pinyin_map": {
            "hua": [
                {"char": "花", "is_target": True,  "distractor_type": None},
                {"char": "华", "is_target": False, "distractor_type": "homophone"},
                {"char": "画", "is_target": False, "distractor_type": "homophone"},
                {"char": "化", "is_target": False, "distractor_type": "homophone"},
            ],
            "yuan": [
                {"char": "园", "is_target": True,  "distractor_type": None},
                {"char": "圆", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "远", "is_target": False, "distractor_type": "homophone"},
                {"char": "院", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "huayuan": [
                {"char": "花园", "is_target": True,  "distractor_type": None},
                {"char": "华园", "is_target": False, "distractor_type": "homophone"},
                {"char": "花圆", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "画院", "is_target": False, "distractor_type": "graphic_similar"},
            ],
        },
        "example_sentence": "____里有很多花。",
        "meaning_text": {
            "zh": "种了很多花的地方，可以散步看花。",
            "en": "A place with many flowers, where you can walk and enjoy them.",
            "vi": "Một nơi có nhiều hoa, có thể đi dạo ngắm hoa.",
            "ja": "たくさんの花が植えられている場所、散歩しながら花を楽しめる。",
            "ko": "많은 꽃이 심어진 곳, 산책하며 꽃을 즐길 수 있다.",
        },
        "prompts": PROMPTS_MEANING,
    },
    {
        "question_type": "meaning_to_char",
        "stimulus_pinyin": "tài yáng",
        "target_word": "太阳",
        "char_count": 2,
        "pinyin_map": {
            "tai": [
                {"char": "太", "is_target": True,  "distractor_type": None},
                {"char": "台", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "抬", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "态", "is_target": False, "distractor_type": "homophone"},
            ],
            "yang": [
                {"char": "阳", "is_target": True,  "distractor_type": None},
                {"char": "羊", "is_target": False, "distractor_type": "homophone"},
                {"char": "洋", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "样", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "taiyang": [
                {"char": "太阳", "is_target": True,  "distractor_type": None},
                {"char": "太羊", "is_target": False, "distractor_type": "homophone"},
                {"char": "台阳", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "太洋", "is_target": False, "distractor_type": "graphic_similar"},
            ],
        },
        "example_sentence": "____从东边升起来了。",
        "meaning_text": {
            "zh": "白天天空中最亮的东西，给我们光和热。",
            "en": "The brightest thing in the sky during the day, gives us light and heat.",
            "vi": "Thứ sáng nhất trên bầu trời ban ngày, cho chúng ta ánh sáng và nhiệt.",
            "ja": "昼間の空で一番明るいもの、光と熱を与えてくれる。",
            "ko": "낮 하늘에서 가장 밝은 것, 빛과 열을 준다.",
        },
        "prompts": PROMPTS_MEANING,
    },
    {
        "question_type": "meaning_to_char",
        "stimulus_pinyin": "yī fú",
        "target_word": "衣服",
        "char_count": 2,
        "pinyin_map": {
            "yi": [
                {"char": "衣", "is_target": True,  "distractor_type": None},
                {"char": "一", "is_target": False, "distractor_type": "homophone"},
                {"char": "医", "is_target": False, "distractor_type": "homophone"},
                {"char": "依", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "fu": [
                {"char": "服", "is_target": True,  "distractor_type": None},
                {"char": "福", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "复", "is_target": False, "distractor_type": "homophone"},
                {"char": "富", "is_target": False, "distractor_type": "homophone"},
            ],
            "yifu": [
                {"char": "衣服", "is_target": True,  "distractor_type": None},
                {"char": "一服", "is_target": False, "distractor_type": "homophone"},
                {"char": "衣福", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "医服", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "example_sentence": "今天很冷，要多穿____。",
        "meaning_text": {
            "zh": "穿在身上的东西，像衬衫、裤子、裙子。",
            "en": "Things you wear on your body, like shirts, pants, skirts.",
            "vi": "Thứ mặc trên người, như áo, quần, váy.",
            "ja": "体に着るもの、シャツ、ズボン、スカートなど。",
            "ko": "몸에 입는 것, 셔츠, 바지, 치마 등.",
        },
        "prompts": PROMPTS_MEANING,
    },

    # ================================================================
    #  Type 4: error_correction — 改正电写错别字
    # ================================================================
    {
        "question_type": "error_correction",
        "stimulus_pinyin": "kāng kǎi",   # 隐藏，正确答案的拼音
        "target_word": "慷慨",
        "char_count": 2,
        "pinyin_map": {
            "kang": [
                {"char": "慷", "is_target": True,  "distractor_type": None},
                {"char": "康", "is_target": False, "distractor_type": "homophone"},
                {"char": "扛", "is_target": False, "distractor_type": "homophone"},
                {"char": "亢", "is_target": False, "distractor_type": "homophone"},
            ],
            "kai": [
                {"char": "慨", "is_target": True,  "distractor_type": None},
                {"char": "凯", "is_target": False, "distractor_type": "homophone"},
                {"char": "楷", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "开", "is_target": False, "distractor_type": "homophone"},
            ],
            "kangkai": [
                {"char": "慷慨", "is_target": True,  "distractor_type": None},
                {"char": "康凯", "is_target": False, "distractor_type": "homophone"},
                {"char": "慷概", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "忼慨", "is_target": False, "distractor_type": "graphic_similar"},
            ],
        },
        "error_sentence": "他为人非常<b>康凯</b>，经常捐款。",
        "error_word": "康凯",
        "prompts": PROMPTS_CORRECT,
    },
    {
        "question_type": "error_correction",
        "stimulus_pinyin": "ān jìng",
        "target_word": "安静",
        "char_count": 2,
        "pinyin_map": {
            "an": [
                {"char": "安", "is_target": True,  "distractor_type": None},
                {"char": "按", "is_target": False, "distractor_type": "homophone"},
                {"char": "暗", "is_target": False, "distractor_type": "homophone"},
                {"char": "案", "is_target": False, "distractor_type": "homophone"},
            ],
            "jing": [
                {"char": "静", "is_target": True,  "distractor_type": None},
                {"char": "净", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "竞", "is_target": False, "distractor_type": "homophone"},
                {"char": "境", "is_target": False, "distractor_type": "homophone"},
            ],
            "anjing": [
                {"char": "安静", "is_target": True,  "distractor_type": None},
                {"char": "安净", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "按静", "is_target": False, "distractor_type": "homophone"},
                {"char": "暗静", "is_target": False, "distractor_type": "homophone"},
            ],
        },
        "error_sentence": "图书馆要<b>安净</b>，请不要说话。",
        "error_word": "安净",
        "prompts": PROMPTS_CORRECT,
    },
    {
        "question_type": "error_correction",
        "stimulus_pinyin": "bāng máng",
        "target_word": "帮忙",
        "char_count": 2,
        "pinyin_map": {
            "bang": [
                {"char": "帮", "is_target": True,  "distractor_type": None},
                {"char": "邦", "is_target": False, "distractor_type": "homophone"},
                {"char": "绑", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "旁", "is_target": False, "distractor_type": "near_homophone"},
            ],
            "mang": [
                {"char": "忙", "is_target": True,  "distractor_type": None},
                {"char": "芒", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "盲", "is_target": False, "distractor_type": "homophone"},
                {"char": "茫", "is_target": False, "distractor_type": "graphic_similar"},
            ],
            "bangmang": [
                {"char": "帮忙", "is_target": True,  "distractor_type": None},
                {"char": "邦忙", "is_target": False, "distractor_type": "homophone"},
                {"char": "帮芒", "is_target": False, "distractor_type": "graphic_similar"},
                {"char": "旁忙", "is_target": False, "distractor_type": "near_homophone"},
            ],
        },
        "error_sentence": "你可以<b>邦忙</b>我拿一下东西吗？",
        "error_word": "邦忙",
        "prompts": PROMPTS_CORRECT,
    },
]


def seed():
    conn = sqlite3.connect(DB_PATH)
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    conn.execute("DELETE FROM experiment_data")
    conn.execute("DELETE FROM questions")

    type_counts = {}
    for q in QUESTIONS:
        qt = q["question_type"]
        type_counts[qt] = type_counts.get(qt, 0) + 1
        conn.execute(
            """INSERT INTO questions
               (question_type, stimulus_pinyin, target_word, char_count,
                pinyin_map, example_sentence, prompts,
                meaning_text, error_sentence, error_word,
                image_url, audio_url)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                qt,
                q["stimulus_pinyin"],
                q["target_word"],
                q["char_count"],
                json.dumps(q["pinyin_map"], ensure_ascii=False),
                q.get("example_sentence", ""),
                json.dumps(q.get("prompts", {}), ensure_ascii=False),
                json.dumps(q.get("meaning_text", {}), ensure_ascii=False),
                q.get("error_sentence", ""),
                q.get("error_word", ""),
                q.get("image_url"),
                q.get("audio_url"),
            ),
        )

    conn.commit()
    conn.close()
    print(f"Seeded {len(QUESTIONS)} questions into {DB_PATH}")
    for qt, n in sorted(type_counts.items()):
        print(f"  {qt}: {n}")


if __name__ == "__main__":
    seed()
