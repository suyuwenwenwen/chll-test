#!/usr/bin/env python3
"""题库生成器 — 根据下方定义生成 data/questions/<level>/<type>/questions.json。

用法：
    python tools/build_question_banks.py

生成后 JSON 即为题库源文件，可直接编辑；如需整体重构再运行本脚本。
难度分级依据《新版HSK考试大纲》认读字表/词汇表（HSK1-2 与 HSK3-4）。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "questions")

# ── 通用提示语模板 ─────────────────────────────────────────
def fill_blank_prompt():
    return {
        "zh": "请选择正确的字填空：",
        "en": "Choose the correct character to fill in the blank:",
        "vi": "Chọn chữ đúng để điền vào chỗ trống:",
        "ja": "空欄に入る正しい漢字を選んでください：",
        "ko": "빈칸에 들어갈 올바른 한자를 선택하세요:",
    }

def meaning_prompt(zh, en, vi, ja, ko):
    # 保留：形旁辨析把问题放进 stimulus_context（大字），引导语用短指令
    return {
        "zh": f"下面哪个字跟「{zh}」有关？",
        "en": f"Which character relates to '{en}'?",
        "vi": f"Chữ nào liên quan đến '{vi}'?",
        "ja": f"「{ja}」に関係する漢字はどれですか？",
        "ko": f"다음 중 '{ko}'과(와) 관련된 한자는?",
    }

def select_word_prompt():
    """短指令：请选择正确的字"""
    return {
        "zh": "请选择正确的字：",
        "en": "Choose the correct character:",
        "vi": "Chọn chữ đúng:",
        "ja": "正しい漢字を選んでください：",
        "ko": "올바른 한자를 선택하세요:",
    }

def select_pinyin_prompt():
    """短指令：请选择正确的拼音"""
    return {
        "zh": "请选择正确的拼音：",
        "en": "Choose the correct pinyin:",
        "vi": "Chọn phiên âm đúng:",
        "ja": "正しいピンインを選んでください：",
        "ko": "올바른 병음을 선택하세요:",
    }

def pinyin_prompt(show_pinyin, hint=""):
    if show_pinyin:
        return {
            "zh": "请根据拼音输入正确的汉字：",
            "en": "Type the correct characters for the pinyin:",
            "vi": "Vui lòng nhập chữ Hán đúng theo phiên âm:",
            "ja": "ピンインに従って正しい漢字を入力してください：",
            "ko": "병음에 따라 올바른 한자를 입력하세요：",
        }
    return {
        "zh": f"请根据语境输入对应的汉字（提示：{hint}）：",
        "en": f"Type the characters based on context (hint: {hint}):",
        "vi": f"Nhập chữ Hán theo ngữ cảnh (gợi ý: {hint}):",
        "ja": f"文脈に基づいて漢字を入力してください（ヒント：{hint}）：",
        "ko": f"문맥에 따라 한자를 입력하세요 (힌트: {hint}):",
    }

def phonetic_prompt(word_zh):
    return {
        "zh": f"「{word_zh}」的正确拼音是哪一个？",
        "en": f"Which is the correct pinyin for '{word_zh}'?",
        "vi": f"Đâu là phiên âm đúng của '{word_zh}'?",
        "ja": f"「{word_zh}」の正しいピンインはどれですか？",
        "ko": f"'{word_zh}'의 올바른 병음은?",
    }

def opts(chars, target, types):
    """chars: 选项文本列表；target: 正确项；types: 与 chars 对应的干扰类型列表（None 表示目标）。"""
    out = []
    for ch, t in zip(chars, types):
        out.append({"char": ch, "is_target": (ch == target), "distractor_type": t})
    return out

# ── 题目定义：每个 level 一个 dict {qtype: [questions]} ────
BANKS = {
    "hsk12": {
        "selection_radical": [
            {
                "id": "sr_hsk12_001",
                "stimulus_context": "哪个字跟「说话、请求」有关？",
                "target_word": "请",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "请", "is_target": True, "distractor_type": None},
                    {"char": "情", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "晴", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "睛", "is_target": False, "distractor_type": "same_phonetic"},
                ],
            },
            {
                "id": "sr_hsk12_002",
                "stimulus_context": "哪个字跟「水」有关？",
                "target_word": "洗",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "洗", "is_target": True, "distractor_type": None},
                    {"char": "说", "is_target": False, "distractor_type": "different_radical"},
                    {"char": "听", "is_target": False, "distractor_type": "different_radical"},
                    {"char": "唱", "is_target": False, "distractor_type": "different_radical"},
                ],
            },
            {
                "id": "sr_hsk12_003",
                "stimulus_context": "哪个字表示「用手做的动作」？",
                "target_word": "打",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "打", "is_target": True, "distractor_type": None},
                    {"char": "妈", "is_target": False, "distractor_type": "different_radical"},
                    {"char": "晚", "is_target": False, "distractor_type": "different_radical"},
                    {"char": "快", "is_target": False, "distractor_type": "different_radical"},
                ],
            },
        ],
        "pinyin_input": [
            {
                "id": "pi_hsk12_001",
                "target_word": "谢谢",
                "show_pinyin": True,
                "stimulus_pinyin": "xiè xie",
                "stimulus_context": "朋友帮我拿东西，我说：“____！”",
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk12_002",
                "target_word": "学校",
                "show_pinyin": True,
                "stimulus_pinyin": "xué xiào",
                "stimulus_context": "我每天去____上课、学习。",
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk12_003",
                "target_word": "买",
                "show_pinyin": False,
                "stimulus_pinyin": "",
                "stimulus_context": "妈妈去超市____水果和牛奶。",
                "prompt_i18n": pinyin_prompt(False, "mǎi"),
                "phonetic_trap": {"enabled": True, "target_type": "tone", "description": "测试声调：mǎi（买）还是 mài（卖）"},
            },
        ],
        "selection_phonetic": [
            {
                "id": "sp_hsk12_001",
                "stimulus_context": "睡觉",
                "target_word": "shuìjiào",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "shuìjiào", "is_target": True, "distractor_type": None},
                    {"char": "shuíjiào", "is_target": False, "distractor_type": "tone_confusion"},
                    {"char": "suìjiào", "is_target": False, "distractor_type": "retroflex_confusion"},
                    {"char": "shuìjào", "is_target": False, "distractor_type": "tone_confusion"},
                ],
            },
            {
                "id": "sp_hsk12_002",
                "stimulus_context": "四",
                "target_word": "sì",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "sì", "is_target": True, "distractor_type": None},
                    {"char": "shì", "is_target": False, "distractor_type": "retroflex_confusion"},
                    {"char": "sí", "is_target": False, "distractor_type": "tone_confusion"},
                    {"char": "xì", "is_target": False, "distractor_type": "initial_confusion"},
                ],
            },
            {
                "id": "sp_hsk12_003",
                "stimulus_context": "钱",
                "target_word": "qián",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "qián", "is_target": True, "distractor_type": None},
                    {"char": "qiáng", "is_target": False, "distractor_type": "nasal_confusion"},
                    {"char": "qiǎn", "is_target": False, "distractor_type": "tone_confusion"},
                    {"char": "qiàn", "is_target": False, "distractor_type": "tone_nasal_confusion"},
                ],
            },
        ],
        "selection_context": [
            {
                "id": "sc_hsk12_001",
                "stimulus_context": "我们____是学生。",
                "target_word": "都",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "都", "is_target": True, "distractor_type": None},
                    {"char": "多", "is_target": False, "distractor_type": "homophone_low_freq"},
                    {"char": "对", "is_target": False, "distractor_type": "homophone_high_freq"},
                    {"char": "到", "is_target": False, "distractor_type": "homophone_high_freq"},
                ],
            },
            {
                "id": "sc_hsk12_002",
                "stimulus_context": "今天天气____好。",
                "target_word": "很",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "很", "is_target": True, "distractor_type": None},
                    {"char": "跟", "is_target": False, "distractor_type": "homophone_high_freq"},
                    {"char": "根", "is_target": False, "distractor_type": "homophone_low_freq"},
                    {"char": "狠", "is_target": False, "distractor_type": "homophone_irrelevant"},
                ],
            },
            {
                "id": "sc_hsk12_003",
                "stimulus_context": "我____一个中国朋友。",
                "target_word": "有",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "有", "is_target": True, "distractor_type": None},
                    {"char": "又", "is_target": False, "distractor_type": "homophone_high_freq"},
                    {"char": "友", "is_target": False, "distractor_type": "homophone_high_freq"},
                    {"char": "右", "is_target": False, "distractor_type": "homophone_low_freq"},
                ],
            },
        ],
        "selection_graphic": [
            {
                "id": "sg_hsk12_001",
                "stimulus_context": "妈妈去超市____东西。",
                "target_word": "买",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "买", "is_target": True, "distractor_type": None},
                    {"char": "卖", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "实", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "头", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
            {
                "id": "sg_hsk12_002",
                "stimulus_context": "今____是星期五。",
                "target_word": "天",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "天", "is_target": True, "distractor_type": None},
                    {"char": "大", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "太", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "人", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
            {
                "id": "sg_hsk12_003",
                "stimulus_context": "现在是上____，我们十点上课。",
                "target_word": "午",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "午", "is_target": True, "distractor_type": None},
                    {"char": "牛", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "千", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "十", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
        ],
    },
    "hsk34": {
        "selection_radical": [
            {
                "id": "sr_hsk34_001",
                "stimulus_context": "哪个字跟「水」有关？",
                "target_word": "河",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "河", "is_target": True, "distractor_type": None},
                    {"char": "何", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "阿", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "啊", "is_target": False, "distractor_type": "same_phonetic"},
                ],
            },
            {
                "id": "sr_hsk34_002",
                "stimulus_context": "哪个字跟「手」有关？",
                "target_word": "搬",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "搬", "is_target": True, "distractor_type": None},
                    {"char": "班", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "板", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "般", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
            {
                "id": "sr_hsk34_003",
                "stimulus_context": "哪个字表示「干净、明白」的意思？",
                "target_word": "清",
                "prompt_i18n": select_word_prompt(),
                "options": [
                    {"char": "清", "is_target": True, "distractor_type": None},
                    {"char": "请", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "情", "is_target": False, "distractor_type": "same_phonetic"},
                    {"char": "晴", "is_target": False, "distractor_type": "same_phonetic"},
                ],
            },
        ],
        "pinyin_input": [
            {
                "id": "pi_hsk34_001",
                "target_word": "健康",
                "show_pinyin": True,
                "stimulus_pinyin": "jiàn kāng",
                "stimulus_context": "多运动，身体才会____。",
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk34_002",
                "target_word": "旅行",
                "show_pinyin": True,
                "stimulus_pinyin": "lǚ xíng",
                "stimulus_context": "暑假我想和朋友一起去北京____。",
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk34_003",
                "target_word": "终于",
                "show_pinyin": False,
                "stimulus_pinyin": "",
                "stimulus_context": "等了一个小时，公交车____来了。",
                "prompt_i18n": pinyin_prompt(False, "zhōng yú"),
                "phonetic_trap": {"enabled": True, "target_type": "retroflex", "description": "测试平翘舌音：zhōng 还是 zōng"},
            },
        ],
        "selection_phonetic": [
            {
                "id": "sp_hsk34_001",
                "stimulus_context": "健康",
                "target_word": "jiànkāng",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "jiànkāng", "is_target": True, "distractor_type": None},
                    {"char": "jiāngkāng", "is_target": False, "distractor_type": "nasal_confusion"},
                    {"char": "xiànkāng", "is_target": False, "distractor_type": "initial_confusion"},
                    {"char": "jiànkang", "is_target": False, "distractor_type": "tone_confusion"},
                ],
            },
            {
                "id": "sp_hsk34_002",
                "stimulus_context": "旅行",
                "target_word": "lǚxíng",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "lǚxíng", "is_target": True, "distractor_type": None},
                    {"char": "nǚxíng", "is_target": False, "distractor_type": "ln_confusion"},
                    {"char": "lǚxīn", "is_target": False, "distractor_type": "nasal_confusion"},
                    {"char": "lǚxín", "is_target": False, "distractor_type": "tone_confusion"},
                ],
            },
            {
                "id": "sp_hsk34_003",
                "stimulus_context": "清楚",
                "target_word": "qīngchu",
                "prompt_i18n": select_pinyin_prompt(),
                "options": [
                    {"char": "qīngchu", "is_target": True, "distractor_type": None},
                    {"char": "qīngchǔ", "is_target": False, "distractor_type": "tone_confusion"},
                    {"char": "qíngchu", "is_target": False, "distractor_type": "tone_confusion"},
                    {"char": "qīnchu", "is_target": False, "distractor_type": "nasal_confusion"},
                ],
            },
        ],
        "selection_context": [
            {
                "id": "sc_hsk34_001",
                "stimulus_context": "他____来中国三个月，已经会说很多中文了。",
                "target_word": "才",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "才", "is_target": True, "distractor_type": None},
                    {"char": "就", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "在", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "再", "is_target": False, "distractor_type": "grammar_homophone"},
                ],
            },
            {
                "id": "sc_hsk34_002",
                "stimulus_context": "门____他关上了。",
                "target_word": "被",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "被", "is_target": True, "distractor_type": None},
                    {"char": "把", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "比", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "让", "is_target": False, "distractor_type": "grammar_homophone"},
                ],
            },
            {
                "id": "sc_hsk34_003",
                "stimulus_context": "你想喝茶____咖啡？",
                "target_word": "还是",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "还是", "is_target": True, "distractor_type": None},
                    {"char": "或者", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "总是", "is_target": False, "distractor_type": "grammar_homophone"},
                    {"char": "一直", "is_target": False, "distractor_type": "grammar_homophone"},
                ],
            },
        ],
        "selection_graphic": [
            {
                "id": "sg_hsk34_001",
                "stimulus_context": "他____经吃过饭了。",
                "target_word": "已",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "已", "is_target": True, "distractor_type": None},
                    {"char": "己", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "巴", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "也", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
            {
                "id": "sg_hsk34_002",
                "stimulus_context": "今天是周____，不用上班。",
                "target_word": "末",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "末", "is_target": True, "distractor_type": None},
                    {"char": "未", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "来", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "东", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
            {
                "id": "sg_hsk34_003",
                "stimulus_context": "他每天早上____查身体，很注意健康。",
                "target_word": "检",
                "prompt_i18n": fill_blank_prompt(),
                "options": [
                    {"char": "检", "is_target": True, "distractor_type": None},
                    {"char": "脸", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "险", "is_target": False, "distractor_type": "graphic_similar"},
                    {"char": "验", "is_target": False, "distractor_type": "graphic_similar"},
                ],
            },
        ],
    },
}

# ── 作文题（两级别共用同一话题，含 3 张顺序图片） ──────────
ESSAY = {
    "id": "es_{level}_001",
    "question_type": "essay",
    "target_word": "",
    "images": [
        "img/essay/essay1_arrive.jpg",
        "img/essay/essay2_order.jpg",
        "img/essay/essay3_dine.jpg",
    ],
    "scenario_i18n": {
        "zh": "你的好朋友第一次来中国，你们一起去了一家「老北京风味餐馆」。\n\n请按照图片顺序（1 进店 → 2 点菜 → 3 享用），用中文写下这次吃饭的故事。\n\n写得越多越好，我们很想知道你的想法！",
        "en": "Your good friend is visiting China for the first time, and you take them to an old Beijing-style restaurant.\n\nLook at the three pictures in order (1 arrive → 2 order → 3 enjoy) and write the story of this meal in Chinese.\n\nThe more you write, the better — we would love to hear your story!",
        "vi": "Người bạn thân của bạn lần đầu đến Trung Quốc, hai người cùng đến một nhà hàng phong cách Bắc Kinh cổ.\n\nHãy nhìn ba bức tranh theo thứ tự (1 vào quán → 2 gọi món → 3 thưởng thức) và viết câu chuyện bữa ăn này bằng tiếng Trung.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết câu chuyện của bạn!",
        "ja": "親友が初めて中国に来ました。あなたはその友達を「老北京風味レストラン」に連れて行きます。\n\n3枚の絵の順番（1 入店 → 2 注文 → 3 食事）に沿って、中国語でこの食事の物語を書いてください。\n\nたくさん書けば書くほど嬉しいです。",
        "ko": "당신의 좋은 친구가 처음으로 중국에 왔습니다. 두 사람은 함께 '올드베이징(老北京) 풍미 식당'에 갑니다.\n\n세 장의 그림 순서(1 입장 → 2 주문 → 3 식사)를 보고 중국어로 이번 식사 이야기를 써 보세요.\n\n많이 쓸수록 좋습니다. 당신의 이야기를 듣고 싶어요!",
    },
    "prompt_i18n": {
        "zh": "请根据三张图片，用中文写一写这个故事（写得越多越好！）",
        "en": "Look at the three pictures and write the story in Chinese (write as much as you can!)",
        "vi": "Hãy nhìn ba bức tranh và viết câu chuyện bằng tiếng Trung (viết càng nhiều càng tốt!)",
        "ja": "3枚の絵を見て、中国語で物語を書いてください（たくさん書いてください！）",
        "ko": "세 장의 그림을 보고 중국어로 이야기를 써 보세요 (많이 쓸수록 좋아요!)",
    },
    "hints_i18n": {
        "zh": "提示词：餐馆、菜单、点菜、北京烤鸭、小笼包、麻婆豆腐、好吃、味道、朋友、下次",
        "en": "Hint words: restaurant, menu, order, Beijing roast duck, xiaolongbao, mapo tofu, delicious, taste, friend, next time",
        "vi": "Từ gợi ý: nhà hàng, thực đơn, gọi món, vịt quay Bắc Kinh, sủi cảo, đậu phụ Mapo, ngon, vị, bạn bè, lần sau",
        "ja": "ヒント：レストラン、メニュー、注文、北京ダック、小籠包、麻婆豆腐、おいしい、味、友達、次回",
        "ko": "힌트: 식당, 메뉴, 주문, 베이징 덕, 샤오룽바오, 마파두부, 맛있다, 맛, 친구, 다음에",
    },
    "min_chars": 0,
    "max_chars": 500,
    "time_limit_seconds": 600,
    "chat_style": True,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for level, types in BANKS.items():
        for qtype, questions in types.items():
            dirpath = os.path.join(OUT, level, qtype)
            os.makedirs(dirpath, exist_ok=True)
            path = os.path.join(dirpath, "questions.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(questions, f, ensure_ascii=False, indent=2)
            print(f"[gen] {level}/{qtype}: {len(questions)} questions")

        # 作文题：两级别共用同一话题
        essay = dict(ESSAY)
        essay["id"] = f"es_{level}_001"
        dirpath = os.path.join(OUT, level, "essay")
        os.makedirs(dirpath, exist_ok=True)
        path = os.path.join(dirpath, "questions.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([essay], f, ensure_ascii=False, indent=2)
        print(f"[gen] {level}/essay: 1 question (shared topic)")

    print("Done.")


if __name__ == "__main__":
    main()
