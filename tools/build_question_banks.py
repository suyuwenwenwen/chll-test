#!/usr/bin/env python3
"""题库生成器 — 根据下方定义生成 data/questions/<level>/<type>/questions.json。

用法：
    python tools/build_question_banks.py

生成后 JSON 即为题库源文件，可直接编辑；如需整体重构再运行本脚本。
难度分级依据《新版HSK考试大纲》认读字表/词汇表（HSK1-2 与 HSK3-4）。
每个 question 均含 stimulus_i18n（中文题干在各语言的翻译），前端在中文题干下平实显示。
每级作文 2 道（两级别共用）：① 看图写话（带 3 张顺序图片）；② 文字作文（故乡主题）。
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


# ── 翻译辅助：stimulus_i18n = {en, vi, ja, ko}（zh 即 stimulus_context） ──
def tr(en, vi, ja, ko):
    return {"en": en, "vi": vi, "ja": ja, "ko": ko}


# ── 题目定义：每个 level 一个 dict {qtype: [questions]} ────
BANKS = {
    "hsk12": {
        "selection_radical": [
            {
                "id": "sr_hsk12_001",
                "stimulus_context": "哪个字跟「说话、请求」有关？",
                "stimulus_i18n": tr(
                    "Which character relates to speaking / requesting?",
                    "Chữ nào liên quan đến nói / yêu cầu?",
                    "「話す・お願いする」に関係する漢字はどれですか？",
                    "다음 중 '말하다, 부탁하다'와 관련된 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "Which character relates to water?",
                    "Chữ nào liên quan đến nước?",
                    "「水」に関係する漢字はどれですか？",
                    "다음 중 '물'과 관련된 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "Which character means a hand action?",
                    "Chữ nào chỉ hành động dùng tay?",
                    "「手で行う動作」を表す漢字はどれですか？",
                    "'손으로 하는 동작'을 나타내는 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "My friend helps me carry things, and I say: \u201c____!\u201d",
                    "Bạn giúp tôi cầm đồ, tôi nói: \u201c____!\u201d",
                    "友達が荷物を持ってくれました。私は「____！」と言います。",
                    "친구가 내 짐을 들어줘서 나는 \"____!\"라고 말합니다.",
                ),
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk12_002",
                "target_word": "学校",
                "show_pinyin": True,
                "stimulus_pinyin": "xué xiào",
                "stimulus_context": "我每天去____上课、学习。",
                "stimulus_i18n": tr(
                    "I go to ____ every day to attend class and study.",
                    "Mỗi ngày tôi đến ____ để học bài.",
                    "私は毎日____へ行って授業を受け、勉強します。",
                    "나는 매일 ____에 가서 수업을 듣고 공부합니다.",
                ),
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk12_003",
                "target_word": "买",
                "show_pinyin": False,
                "stimulus_pinyin": "",
                "stimulus_context": "妈妈去超市____水果和牛奶。",
                "stimulus_i18n": tr(
                    "Mom goes to the supermarket to ____ fruit and milk.",
                    "Mẹ đi siêu thị để ____ trái cây và sữa.",
                    "母はスーパーへ果物と牛乳を____に行きます。",
                    "엄마는 슈퍼마켓에 가서 과일과 우유를 ____.",
                ),
                "prompt_i18n": pinyin_prompt(False, "mǎi"),
                "phonetic_trap": {"enabled": True, "target_type": "tone", "description": "测试声调：mǎi（买）还是 mài（卖）"},
            },
        ],
        "selection_phonetic": [
            {
                "id": "sp_hsk12_001",
                "stimulus_context": "睡觉",
                "stimulus_i18n": tr("sleep", "ngủ", "寝る", "자다"),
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
                "stimulus_i18n": tr("four", "bốn", "四（よん）", "넷(사)"),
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
                "stimulus_i18n": tr("money", "tiền", "お金", "돈"),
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
                "stimulus_i18n": tr(
                    "We ____ are students.",
                    "Chúng tôi ____ là học sinh.",
                    "私たち____は学生です。",
                    "우리____은(는) 학생입니다.",
                ),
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
                "stimulus_i18n": tr(
                    "The weather is ____ good today.",
                    "Hôm nay thời tiết ____ tốt.",
                    "今日の天気は____いいです。",
                    "오늘 날씨가 ____ 좋습니다.",
                ),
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
                "stimulus_i18n": tr(
                    "I ____ a Chinese friend.",
                    "Tôi ____ một người bạn Trung Quốc.",
                    "私____中国人の友達がいます。",
                    "나는 중국인 친구가 ____.",
                ),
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
                "stimulus_context": "她在商店____了一件新衣服。",
                "stimulus_i18n": tr(
                    "She ____ a new dress in the store.",
                    "Cô ấy ____ một chiếc váy mới ở cửa hàng.",
                    "彼女は店で新しい服を____。",
                    "그녀는 상점에서 새 옷을 ____.",
                ),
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
                "stimulus_i18n": tr(
                    "Today is Friday.",
                    "Hôm nay là thứ Sáu.",
                    "今日は金曜日です。",
                    "오늘은 금요일입니다.",
                ),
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
                "stimulus_i18n": tr(
                    "It is now morning; we have class at ten.",
                    "Bây giờ là buổi sáng, chúng tôi học lúc mười giờ.",
                    "今は午前で、私たちは十時に授業があります。",
                    "지금은 오전이고, 우리는 열 시에 수업이 있습니다.",
                ),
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
                "stimulus_i18n": tr(
                    "Which character relates to water?",
                    "Chữ nào liên quan đến nước?",
                    "「水」に関係する漢字はどれですか？",
                    "다음 중 '물'과 관련된 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "Which character relates to hands?",
                    "Chữ nào liên quan đến tay?",
                    "「手」に関係する漢字はどれですか？",
                    "다음 중 '손'과 관련된 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "Which character means clear / clean?",
                    "Chữ nào có nghĩa là sạch / rõ ràng?",
                    "「清らか・はっきり」という意味の漢字はどれですか？",
                    "'맑다, 분명하다'의 뜻을 가진 한자는?",
                ),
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
                "stimulus_i18n": tr(
                    "Only with more exercise will the body be ____.",
                    "Chỉ khi tập thể dục nhiều, cơ thể mới ____.",
                    "運動を多くすればするほど、体は____になります。",
                    "운동을 많이 해야 몸이 ____해집니다.",
                ),
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk34_002",
                "target_word": "旅行",
                "show_pinyin": True,
                "stimulus_pinyin": "lǚ xíng",
                "stimulus_context": "暑假我想和朋友一起去北京____。",
                "stimulus_i18n": tr(
                    "During summer break I want to ____ to Beijing with a friend.",
                    "Kỳ nghỉ hè tôi muốn cùng bạn ____ đến Bắc Kinh.",
                    "夏休みに友達と一緒に北京へ____たいです。",
                    "여름방학에 친구와 함께 베이징으로 ____ 가고 싶습니다.",
                ),
                "prompt_i18n": pinyin_prompt(True),
                "phonetic_trap": {"enabled": False},
            },
            {
                "id": "pi_hsk34_003",
                "target_word": "终于",
                "show_pinyin": False,
                "stimulus_pinyin": "",
                "stimulus_context": "等了一个小时，公交车____来了。",
                "stimulus_i18n": tr(
                    "After waiting for an hour, the bus ____ came.",
                    "Đợi một tiếng, xe buýt ____ đến.",
                    "一時間待って、バスが____来ました。",
                    "한 시간을 기다리니 버스가 ____ 왔습니다.",
                ),
                "prompt_i18n": pinyin_prompt(False, "zhōng yú"),
                "phonetic_trap": {"enabled": True, "target_type": "retroflex", "description": "测试平翘舌音：zhōng 还是 zōng"},
            },
        ],
        "selection_phonetic": [
            {
                "id": "sp_hsk34_001",
                "stimulus_context": "健康",
                "stimulus_i18n": tr("health", "sức khỏe", "健康（けんこう）", "건강"),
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
                "stimulus_i18n": tr("travel", "du lịch", "旅行（りょこう）", "여행"),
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
                "stimulus_i18n": tr("clear", "rõ ràng", "はっきり", "분명하다"),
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
                "stimulus_i18n": tr(
                    "He ____ came to China three months ago, and can already speak a lot of Chinese.",
                    "Anh ấy ____ đến Trung Quốc ba tháng, đã nói được nhiều tiếng Trung rồi.",
                    "彼は三か月前に中国に____来て、もう中国語をたくさん話せます。",
                    "그는 석 달 전에 중국에 ____ 왔는데 벌써 중국어를 많이 할 수 있습니다.",
                ),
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
                "stimulus_i18n": tr(
                    "The door was closed ____ him.",
                    "Cánh cửa ____ anh ấy đóng lại.",
                    "ドアは彼____閉められた。",
                    "문이 그____ 닫혔다.",
                ),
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
                "stimulus_i18n": tr(
                    "Do you want tea ____ coffee?",
                    "Bạn muốn uống trà ____ cà phê?",
                    "お茶____コーヒー、どちらにしますか？",
                    "차____ 커피 중 뭘 마실래요?",
                ),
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
                "stimulus_i18n": tr(
                    "He has ____ eaten.",
                    "Anh ấy ____ ăn cơm rồi.",
                    "彼は____食事を済ませました。",
                    "그는 ____ 밥을 먹었습니다.",
                ),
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
                "stimulus_i18n": tr(
                    "Today is the weekend, no need to go to work.",
                    "Hôm nay là cuối tuần, không cần đi làm.",
                    "今日は週末で、仕事に行く必要はありません。",
                    "오늘은 주말이라 출근할 필요가 없습니다.",
                ),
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
                "stimulus_i18n": tr(
                    "He ____ his body every morning and pays attention to his health.",
                    "Mỗi sáng anh ấy ____ sức khỏe, rất chú ý đến sức khỏe.",
                    "彼は毎朝体を____して、健康にとても気をつけています。",
                    "그는 매일 아침 몸을 ____하고 건강에 매우 신경 씁니다.",
                ),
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

# ── 作文题 1：看图写话（两级别共用同一话题，含 3 张顺序图片） ──
ESSAY_PICTURE = {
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

# ── 作文题 2：文字作文（故乡主题，两级别共用） ──
ESSAY_HOMETOWN = {
    "id": "es_{level}_002",
    "question_type": "essay",
    "target_word": "",
    "images": [],
    "scenario_i18n": {
        "zh": "如果有朋友来到你的故乡，你会给他/她介绍什么呢？\n\n请用中文写一写：你会带朋友去哪里、吃什么特色美食、看什么新奇有趣的东西。\n\n写得越多越好，我们很想知道你的想法！",
        "en": "If a friend came to your hometown, what would you introduce to him/her?\n\nWrite in Chinese: where would you take your friend, what local food would you eat, and what new and interesting things you would show.\n\nThe more you write, the better — we would love to hear your thoughts!",
        "vi": "Nếu một người bạn đến quê hương của bạn, bạn sẽ giới thiệu gì cho họ?\n\nHãy viết bằng tiếng Trung: bạn sẽ dẫn bạn đến đâu, ăn món đặc sản gì, xem những thứ mới lạ thú vị gì.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
        "ja": "友達があなたの故郷に来たら、何を紹介しますか？\n\n中国語で書いてください：友達をどこへ連れて行くか、どんな名物料理を食べるか、どんな面白いものを見せるか。\n\nたくさん書けば書くほど嬉しいです。",
        "ko": "친구가 당신의 고향에 온다면 무엇을 소개하겠습니까?\n\n중국어로 써 보세요: 친구를 어디로 데려갈지, 어떤 특산 음식을 먹을지, 어떤 새롭고 재미있는 것을 보여줄지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
    },
    "prompt_i18n": {
        "zh": "请用中文写一写你的故乡（写得越多越好！）",
        "en": "Write about your hometown in Chinese (write as much as you can!)",
        "vi": "Hãy viết về quê hương của bạn bằng tiếng Trung (viết càng nhiều càng tốt!)",
        "ja": "故郷について中国語で書いてください（たくさん書いてください！）",
        "ko": "고향에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
    },
    "hints_i18n": {
        "zh": "提示词：家乡、旅游景点、特色美食、小吃、文化、朋友、欢迎、下次",
        "en": "Hint words: hometown, tourist attractions, local food, snacks, culture, friend, welcome, next time",
        "vi": "Từ gợi ý: quê hương, địa điểm du lịch, đặc sản, đồ ăn vặt, văn hóa, bạn bè, chào mừng, lần sau",
        "ja": "ヒント：故郷、観光地、名物料理、軽食、文化、友達、歓迎、次回",
        "ko": "힌트: 고향, 관광지, 향토 음식, 간식, 문화, 친구, 환영, 다음에",
    },
    "min_chars": 0,
    "max_chars": 500,
    "time_limit_seconds": 600,
    "chat_style": True,
}

ESSAYS = [ESSAY_PICTURE, ESSAY_HOMETOWN]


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

        # 作文题：两级别共用同一话题（看图写话 + 故乡文字作文）
        essays = []
        for essay in ESSAYS:
            e = dict(essay)
            e["id"] = essay["id"].format(level=level)
            essays.append(e)
        dirpath = os.path.join(OUT, level, "essay")
        os.makedirs(dirpath, exist_ok=True)
        path = os.path.join(dirpath, "questions.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(essays, f, ensure_ascii=False, indent=2)
        print(f"[gen] {level}/essay: {len(essays)} questions (picture + hometown)")

    print("Done.")


if __name__ == "__main__":
    main()
