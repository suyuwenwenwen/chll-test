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

# ── 作文选题池（两级别共用） ─────────────────────────────
# 每级 2 道作文题，被试从 ESSAY_TOPICS 中自选 2 个话题来写。
# 每个话题含：emoji、多语言标题、多语言题干、多语言引导语、多语言提示词（含中文对应）。
ESSAY_TOPICS = [
    {
        "id": "weekend",
        "emoji": "🌤️",
        "title_i18n": {
            "zh": "我的周末",
            "en": "My Weekend",
            "vi": "Cuối tuần của tôi",
            "ja": "私の週末",
            "ko": "나의 주말",
        },
        "scenario_i18n": {
            "zh": "你的周末通常怎么过？\n\n请用中文写一写：周末你做什么、去哪里、和谁在一起、开不开心。\n\n写得越多越好，我们很想知道你的想法！",
            "en": "How do you usually spend your weekend?\n\nWrite in Chinese: what you do on weekends, where you go, who you are with, and whether you enjoy it.\n\nThe more you write, the better — we would love to hear your thoughts!",
            "vi": "Cuối tuần bạn thường làm gì?\n\nHãy viết bằng tiếng Trung: cuối tuần bạn làm gì, đi đâu, ở cùng ai, có vui không.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
            "ja": "あなたの週末はいつもどのように過ごしていますか？\n\n中国語で書いてください：週末に何をするか、どこへ行くか、誰といるか、楽しいかどうか。\n\nたくさん書けば書くほど嬉しいです。",
            "ko": "당신은 주말에 보통 어떻게 지내나요?\n\n중국어로 써 보세요: 주말에 무엇을 하는지, 어디에 가는지, 누구와 함께하는지, 즐거운지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
        },
        "prompt_i18n": {
            "zh": "请用中文写一写你的周末（写得越多越好！）",
            "en": "Write about your weekend in Chinese (write as much as you can!)",
            "vi": "Hãy viết về cuối tuần của bạn bằng tiếng Trung (viết càng nhiều càng tốt!)",
            "ja": "週末について中国語で書いてください（たくさん書いてください！）",
            "ko": "주말에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
        },
        "hints_i18n": {
            "zh": "提示词：周末、起床、吃饭、学习、朋友、玩、开心、休息",
            "en": "Hint words: 周末(weekend)、起床(get up)、吃饭(eat)、学习(study)、朋友(friend)、玩(have fun)、开心(happy)、休息(rest)",
            "vi": "Từ gợi ý: 周末(ngày cuối tuần)、起床(thức dậy)、吃饭(ăn cơm)、学习(học tập)、朋友(bạn bè)、玩(vui chơi)、开心(vui vẻ)、休息(nghỉ ngơi)",
            "ja": "ヒント：周末(週末)、起床(起きる)、吃饭(食事する)、学习(勉強する)、朋友(友達)、玩(遊ぶ)、开心(楽しい)、休息(休む)",
            "ko": "힌트: 周末(주말)、起床(기상)、吃饭(밥 먹기)、学习(공부)、朋友(친구)、玩(놀기)、开心(기쁨)、休息(휴식)",
        },
    },
    {
        "id": "food",
        "emoji": "🍜",
        "title_i18n": {
            "zh": "我最喜欢的食物",
            "en": "My Favorite Food",
            "vi": "Món ăn yêu thích của tôi",
            "ja": "私の好きな食べ物",
            "ko": "내가 가장 좋아하는 음식",
        },
        "scenario_i18n": {
            "zh": "你最喜欢的食物是什么？\n\n请用中文写一写：它是什么味道、你什么时候吃它、和谁一起吃、为什么喜欢它。\n\n写得越多越好，我们很想知道你的想法！",
            "en": "What is your favorite food?\n\nWrite in Chinese: what it tastes like, when you eat it, who you eat it with, and why you like it.\n\nThe more you write, the better — we would love to hear your thoughts!",
            "vi": "Món ăn bạn thích nhất là gì?\n\nHãy viết bằng tiếng Trung: nó có vị gì, bạn ăn nó khi nào, ăn cùng ai, và tại sao bạn thích nó.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
            "ja": "あなたの一番好きな食べ物は何ですか？\n\n中国語で書いてください：どんな味か、いつ食べるか、誰と食べるか、なぜ好きか。\n\nたくさん書けば書くほど嬉しいです。",
            "ko": "당신이 가장 좋아하는 음식은 무엇인가요?\n\n중국어로 써 보세요: 맛이 어떤지, 언제 먹는지, 누구와 먹는지, 왜 좋아하는지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
        },
        "prompt_i18n": {
            "zh": "请用中文写一写你最喜欢的食物（写得越多越好！）",
            "en": "Write about your favorite food in Chinese (write as much as you can!)",
            "vi": "Hãy viết về món ăn yêu thích của bạn bằng tiếng Trung (viết càng nhiều càng tốt!)",
            "ja": "好きな食べ物について中国語で書いてください（たくさん書いてください！）",
            "ko": "좋아하는 음식에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
        },
        "hints_i18n": {
            "zh": "提示词：好吃、味道、甜的、辣的、妈妈做的、饭馆、朋友、一起",
            "en": "Hint words: 好吃(delicious)、味道(taste)、甜的(sweet)、辣的(spicy)、妈妈做的(mom's cooking)、饭馆(restaurant)、朋友(friend)、一起(together)",
            "vi": "Từ gợi ý: 好吃(ngon)、味道(vị)、甜的(ngọt)、辣的(cay)、妈妈做的(mẹ nấu)、饭馆(nhà hàng)、朋友(bạn bè)、一起(cùng nhau)",
            "ja": "ヒント：好吃(おいしい)、味道(味)、甜的(甘い)、辣的(辛い)、妈妈做的(母の手作り)、饭馆(レストラン)、朋友(友達)、一起(一緒に)",
            "ko": "힌트: 好吃(맛있다)、味道(맛)、甜的(달다)、辣的(맵다)、妈妈做的(엄마가 만든)、饭馆(식당)、朋友(친구)、一起(함께)",
        },
    },
    {
        "id": "family",
        "emoji": "👨‍👩‍👧",
        "title_i18n": {
            "zh": "我的家人",
            "en": "My Family",
            "vi": "Gia đình của tôi",
            "ja": "私の家族",
            "ko": "나의 가족",
        },
        "scenario_i18n": {
            "zh": "请用中文介绍你的家人：你家有谁、他/她们是什么样的人、平时喜欢做什么、你最喜欢谁。\n\n写得越多越好，我们很想知道你的想法！",
            "en": "Introduce your family in Chinese: who is in your family, what they are like, what they like to do, and who you like the most.\n\nThe more you write, the better — we would love to hear your thoughts!",
            "vi": "Hãy giới thiệu gia đình bạn bằng tiếng Trung: gia đình bạn có những ai, họ là người thế nào, họ thích làm gì, bạn thích ai nhất.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
            "ja": "中国語で家族を紹介してください：家族に誰がいるか、どんな人か、普段何をするのが好きか、誰が一番好きか。\n\nたくさん書けば書くほど嬉しいです。",
            "ko": "중국어로 가족을 소개해 보세요: 가족에 누가 있는지, 어떤 사람인지, 평소에 무엇을 좋아하는지, 누구를 가장 좋아하는지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
        },
        "prompt_i18n": {
            "zh": "请用中文写一写你的家人（写得越多越好！）",
            "en": "Write about your family in Chinese (write as much as you can!)",
            "vi": "Hãy viết về gia đình bạn bằng tiếng Trung (viết càng nhiều càng tốt!)",
            "ja": "家族について中国語で書いてください（たくさん書いてください！）",
            "ko": "가족에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
        },
        "hints_i18n": {
            "zh": "提示词：爸爸、妈妈、哥哥、姐姐、弟弟、妹妹、喜欢、一起、帮助",
            "en": "Hint words: 爸爸(dad)、妈妈(mom)、哥哥(older brother)、姐姐(older sister)、弟弟(younger brother)、妹妹(younger sister)、喜欢(like)、一起(together)、帮助(help)",
            "vi": "Từ gợi ý: 爸爸(bố)、妈妈(mẹ)、哥哥(anh trai)、姐姐(chị gái)、弟弟(em trai)、妹妹(em gái)、喜欢(thích)、一起(cùng nhau)、帮助(giúp đỡ)",
            "ja": "ヒント：爸爸(お父さん)、妈妈(お母さん)、哥哥(兄)、姐姐(姉)、弟弟(弟)、妹妹(妹)、喜欢(好き)、一起(一緒に)、帮助(手伝う)",
            "ko": "힌트: 爸爸(아빠)、妈妈(엄마)、哥哥(형/오빠)、姐姐(누나/언니)、弟弟(남동생)、妹妹(여동생)、喜欢(좋아하다)、一起(함께)、帮助(돕다)",
        },
    },
    {
        "id": "pet",
        "emoji": "🐶",
        "title_i18n": {
            "zh": "如果我能养一只宠物",
            "en": "If I Could Have a Pet",
            "vi": "Nếu tôi có thể nuôi một con thú cưng",
            "ja": "ペットを飼えるとしたら",
            "ko": "내가 반려동물을 키울 수 있다면",
        },
        "scenario_i18n": {
            "zh": "如果让你养一只宠物，你会养什么？\n\n请用中文写一写：你想养什么动物、为什么想养它、你会怎么照顾它。\n\n写得越多越好，我们很想知道你的想法！",
            "en": "If you could have a pet, what would you choose?\n\nWrite in Chinese: what animal you would keep, why you want it, and how you would take care of it.\n\nThe more you write, the better — we would love to hear your thoughts!",
            "vi": "Nếu được nuôi một con thú cưng, bạn sẽ nuôi con gì?\n\nHãy viết bằng tiếng Trung: bạn muốn nuôi con gì, tại sao, và bạn sẽ chăm sóc nó thế nào.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
            "ja": "ペットを飼えるとしたら、何を飼いますか？\n\n中国語で書いてください：どんな動物を飼いたいか、なぜ飼いたいか、どう世話するか。\n\nたくさん書けば書くほど嬉しいです。",
            "ko": "반려동물을 키울 수 있다면 무엇을 키우겠습니까?\n\n중국어로 써 보세요: 어떤 동물을 키우고 싶은지, 왜 키우고 싶은지, 어떻게 돌볼지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
        },
        "prompt_i18n": {
            "zh": "请用中文写一写你想养的宠物（写得越多越好！）",
            "en": "Write about the pet you would like in Chinese (write as much as you can!)",
            "vi": "Hãy viết về thú cưng bạn muốn nuôi bằng tiếng Trung (viết càng nhiều càng tốt!)",
            "ja": "飼いたいペットについて中国語で書いてください（たくさん書いてください！）",
            "ko": "키우고 싶은 반려동물에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
        },
        "hints_i18n": {
            "zh": "提示词：狗、猫、可爱、照顾、喂、每天、玩、家",
            "en": "Hint words: 狗(dog)、猫(cat)、可爱(cute)、照顾(take care of)、喂(feed)、每天(every day)、玩(play)、家(home)",
            "vi": "Từ gợi ý: 狗(chó)、猫(mèo)、可爱(đáng yêu)、照顾(chăm sóc)、喂(cho ăn)、每天(mỗi ngày)、玩(chơi)、家(nhà)",
            "ja": "ヒント：狗(犬)、猫(猫)、可爱(かわいい)、照顾(世話する)、喂(餌をやる)、每天(毎日)、玩(遊ぶ)、家(家)",
            "ko": "힌트: 狗(개)、猫(고양이)、可爱(귀엽다)、照顾(돌보다)、喂(먹이 주다)、每天(매일)、玩(놀다)、家(집)",
        },
    },
    {
        "id": "travel",
        "emoji": "✈️",
        "title_i18n": {
            "zh": "我最想去的地方",
            "en": "A Place I Want to Visit",
            "vi": "Nơi tôi muốn đến nhất",
            "ja": "私が行きたい場所",
            "ko": "내가 가장 가고 싶은 곳",
        },
        "scenario_i18n": {
            "zh": "你最想去哪里旅行？\n\n请用中文写一写：你想去哪个城市或国家、那里有什么吸引你、你想和谁一起去、做什么。\n\n写得越多越好，我们很想知道你的想法！",
            "en": "Where would you most like to travel?\n\nWrite in Chinese: which city or country you want to visit, what attracts you there, who you would go with, and what you would do.\n\nThe more you write, the better — we would love to hear your thoughts!",
            "vi": "Bạn muốn đi du lịch ở đâu nhất?\n\nHãy viết bằng tiếng Trung: bạn muốn đến thành phố hay quốc gia nào, điều gì ở đó thu hút bạn, bạn muốn đi cùng ai và làm gì.\n\nViết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!",
            "ja": "一番行きたい旅行先はどこですか？\n\n中国語で書いてください：どの都市や国に行きたいか、何に惹かれるか、誰と行きたいか、何をするか。\n\nたくさん書けば書くほど嬉しいです。",
            "ko": "가장 가고 싶은 여행지는 어디인가요?\n\n중국어로 써 보세요: 어느 도시나 나라에 가고 싶은지, 무엇이 끌리는지, 누구와 가고 싶은지, 무엇을 할지.\n\n많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!",
        },
        "prompt_i18n": {
            "zh": "请用中文写一写你最想去的地方（写得越多越好！）",
            "en": "Write about the place you want to visit in Chinese (write as much as you can!)",
            "vi": "Hãy viết về nơi bạn muốn đến bằng tiếng Trung (viết càng nhiều càng tốt!)",
            "ja": "行きたい場所について中国語で書いてください（たくさん書いてください！）",
            "ko": "가고 싶은 곳에 대해 중국어로 써 보세요 (많이 쓸수록 좋아요!)",
        },
        "hints_i18n": {
            "zh": "提示词：旅行、城市、漂亮、美食、朋友、一起、拍照、开心",
            "en": "Hint words: 旅行(travel)、城市(city)、漂亮(beautiful)、美食(delicious food)、朋友(friend)、一起(together)、拍照(take photos)、开心(happy)",
            "vi": "Từ gợi ý: 旅行(du lịch)、城市(thành phố)、漂亮(đẹp)、美食(đồ ăn ngon)、朋友(bạn bè)、一起(cùng nhau)、拍照(chụp ảnh)、开心(vui vẻ)",
            "ja": "ヒント：旅行(旅行)、城市(都市)、漂亮(きれい)、美食(美食)、朋友(友達)、一起(一緒に)、拍照(写真を撮る)、开心(楽しい)",
            "ko": "힌트: 旅行(여행)、城市(도시)、漂亮(아름답다)、美食(맛있는 음식)、朋友(친구)、一起(함께)、拍照(사진 찍기)、开心(기쁨)",
        },
    },
]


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

        # 作文题：选题池（每级 2 道作文，被试从 ESSAY_TOPICS 中自选 2 个话题写）
        essays = []
        for order in (1, 2):
            essays.append({
                "id": f"es_{level}_{order:03d}",
                "question_type": "essay",
                "target_word": "",
                "images": [],
                "topics": ESSAY_TOPICS,
                "min_chars": 0,
                "max_chars": 500,
                "time_limit_seconds": 600,
                "chat_style": True,
            })
        dirpath = os.path.join(OUT, level, "essay")
        os.makedirs(dirpath, exist_ok=True)
        path = os.path.join(dirpath, "questions.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(essays, f, ensure_ascii=False, indent=2)
        print(f"[gen] {level}/essay: {len(essays)} questions (topic pool: {len(ESSAY_TOPICS)})")

    print("Done.")


if __name__ == "__main__":
    main()
