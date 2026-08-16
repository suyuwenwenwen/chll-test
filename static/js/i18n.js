/* ============================================================
   i18n.js — Internationalization
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  // ── Supported languages ─────────────────────────────────
  const LANGS = [
    { code: 'zh', nativeName: '中文' },
    { code: 'en', nativeName: 'English' },
    { code: 'vi', nativeName: 'Tiếng Việt' },
    { code: 'ja', nativeName: '日本語' },
    { code: 'ko', nativeName: '한국어' },
  ];

  // ── Translation dictionary ──────────────────────────────
  const DICT = {
    zh: {
      app_title: '汉字电写能力诊断',
      app_subtitle: 'Chinese Character E-Writing Diagnostic · CHLLs',
      select_language: '请选择界面语言',
      loading_text: '正在加载…',
      lang_feedback: '选择 {lang} 进行测试',
      lang_next: '下一步 →',

      welcome_title: '欢迎参加测试',
      welcome_desc_line1: '本测试包含选择题、拼音输入题和一篇看图写话，',
      welcome_desc_line2: '最后请根据三张图片，用中文写一个小故事。',
      welcome_desc_line3: '测试大约需要 8 分钟，请保持专注，无需着急。',
      welcome_label: '请填写您的真实姓名或昵称/代号，以便我们区分不同测试者的数据。',
      name_placeholder: '请输入姓名或昵称/代号',
      start_btn: '开始测试',
      error_need_name: '请输入姓名或编号',

      level_title: '请选择您的测试级别',
      level_hint: '请选择与您学习情况最接近的一项',
      level_a_name: 'HSK 1-2 级',
      level_a_desc: '学习中文约 6 个月 ～ 1 年',
      level_b_name: 'HSK 3-4 级',
      level_b_desc: '学习中文约 1.5 ～ 2 年',

      progress_label: '进度',
      stim_prefix_type: '请用键盘输入对应的汉字：',
      stim_prefix_pinyin: '请根据拼音输入正确的汉字：',
      confirm_hint: '按 Ctrl+Enter 或点击按钮确认提交',
      confirm_btn: '确认提交 ✓',
      next_btn: '下一题 →',

      feedback_correct: '✓ 正确',
      feedback_incorrect: '✗ 错误',
      feedback_did_you_mean: '你的答案',

      essay_title: '小作文',
      essay_hint_label: '提示词：',
      essay_chars: '字',
      essay_min_chars: '最少',
      essay_time_left: '剩余时间',
      essay_time_up: '时间到！',
      essay_submit: '提交作文',
      essay_submitted: '已提交，请继续下一题',
      essay_step_prefix: '第',
      essay_step_suffix: '步',
      quiz_section_objective: '一、客观题',
      quiz_section_essay: '二、作文题',
      essay_topic_lead: '接下来是作文题：请选择两个你感兴趣的话题，用中文进行简单的表达。写得越多越好，我们很想知道你的想法！',
      essay_topic_title: '请选择两个感兴趣的话题',
      essay_topic_sub: '选满 2 个后，点「确定」开始写第一个话题',
      essay_topic_count: '已选',
      essay_topic_confirm: '确定，开始写第一个话题',
      essay_topic_need2: '请选满 2 个话题',
      essay_topic_empty: '没有可选的话题了',

      report_title: '诊断报告',
      report_accuracy: '正确率',
      report_score_summary: '答对题目数量',
      report_thank_you: '非常感谢您抽出宝贵时间参加这个测试！😊',
      report_detail_title: '每题详情',
      report_tag_title: '错因分布',
      report_type: '题型',
      report_target: '目标',
      report_your: '你的答案',
      report_total_rt: '总用时',

      fixation_hint: '请注视屏幕中央的十字',

      task_complete_title: '测试完成！',
      task_complete_desc: '感谢您的参与，所有数据已保存。',

      error_title: '提示',
      of: '/',
    },
    en: {
      app_title: 'Chinese Character E-Writing Diagnostic',
      app_subtitle: 'Heritage Learner Character Recognition Test',
      select_language: 'Select Interface Language',
      loading_text: 'Loading…',
      lang_feedback: 'Take the test in {lang}',
      lang_next: 'Next →',

      welcome_title: 'Welcome',
      welcome_desc_line1: 'This test includes multiple-choice questions, pinyin typing tasks, and a picture-based writing task,',
      welcome_desc_line2: 'ending with a short story you write in Chinese from three pictures.',
      welcome_desc_line3: 'It takes about 8 minutes. Please stay focused, no need to rush.',
      welcome_label: 'Please enter your real name or a nickname/code, so we can tell different participants\u2019 data apart.',
      name_placeholder: 'Enter your name or nickname/code',
      start_btn: 'Start Test',
      error_need_name: 'Please enter your name or ID',

      level_title: 'Select Your Test Level',
      level_hint: 'Choose the option closest to your learning situation',
      level_a_name: 'HSK Levels 1–2',
      level_a_desc: 'Learned Chinese for about 6 months – 1 year',
      level_b_name: 'HSK Levels 3–4',
      level_b_desc: 'Learned Chinese for about 1.5 – 2 years',

      progress_label: 'Progress',
      stim_prefix_type: 'Type the corresponding Chinese characters:',
      stim_prefix_pinyin: 'Type the correct characters for the pinyin:',
      confirm_hint: 'Press Ctrl+Enter or click the button to confirm',
      confirm_btn: 'Confirm ✓',
      next_btn: 'Next →',

      feedback_correct: '✓ Correct',
      feedback_incorrect: '✗ Incorrect',
      feedback_did_you_mean: 'Your answer',

      essay_title: 'Essay',
      essay_hint_label: 'Hints:',
      essay_chars: 'chars',
      essay_min_chars: 'Minimum',
      essay_time_left: 'Time Left',
      essay_time_up: "Time's up!",
      essay_submit: 'Submit Essay',
      essay_submitted: 'Submitted. Continue to the next question',
      essay_step_prefix: 'Step ',
      essay_step_suffix: '',
      quiz_section_objective: 'Part 1 · Objective Questions',
      quiz_section_essay: 'Part 2 · Essay Writing',
      essay_topic_lead: 'Now for the essay section: choose TWO topics that interest you and write a short piece in Chinese for each. The more you write, the better — we would love to hear your thoughts!',
      essay_topic_title: 'Choose TWO topics you are interested in',
      essay_topic_sub: 'Pick 2, then press Confirm to start writing',
      essay_topic_count: 'Selected',
      essay_topic_confirm: 'Confirm & write the first one',
      essay_topic_need2: 'Please select 2 topics',
      essay_topic_empty: 'No topics left to choose',

      report_title: 'Diagnostic Report',
      report_accuracy: 'Accuracy',
      report_score_summary: 'Number of correct answers',
      report_thank_you: 'Thank you so much for taking the time to take this test! \uD83D\uDE0A',
      report_detail_title: 'Question Details',
      report_tag_title: 'Error Distribution',
      report_type: 'Type',
      report_target: 'Target',
      report_your: 'Your Answer',
      report_total_rt: 'Total Time',

      fixation_hint: 'Look at the cross in the center of the screen',

      task_complete_title: 'Test Complete!',
      task_complete_desc: 'Thank you for participating. All data has been saved.',

      error_title: 'Notice',
      of: '/',
    },
    vi: {
      app_title: 'Chẩn Đoán Nhập Chữ Hán',
      app_subtitle: 'Kiểm Tra Nhận Diện Chữ Hán · CHLLs',
      select_language: 'Chọn Ngôn Ngữ Giao Diện',
      loading_text: 'Đang tải…',
      lang_feedback: 'Làm bài kiểm tra bằng {lang}',
      lang_next: 'Tiếp Theo →',

      welcome_title: 'Chào Mừng',
      welcome_desc_line1: 'Bài kiểm tra gồm câu hỏi trắc nghiệm, gõ pinyin và một bài viết theo tranh,',
      welcome_desc_line2: 'và kết thúc bằng một câu chuyện ngắn bạn viết bằng tiếng Trung từ ba bức tranh.',
      welcome_desc_line3: 'Khoảng 8 phút. Hãy tập trung, không cần vội.',
      welcome_label: 'Vui lòng nhập tên thật hoặc biệt danh/mã số của bạn để chúng tôi phân biệt dữ liệu giữa các người tham gia.',
      name_placeholder: 'Nhập tên hoặc biệt danh/mã số',
      start_btn: 'Bắt Đầu',
      error_need_name: 'Vui lòng nhập tên hoặc mã số',

      level_title: 'Chọn Cấp Độ Bài Kiểm Tra',
      level_hint: 'Chọn mục gần nhất với tình hình học tập của bạn',
      level_a_name: 'HSK cấp 1-2',
      level_a_desc: 'Học tiếng Trung khoảng 6 tháng – 1 năm',
      level_b_name: 'HSK cấp 3-4',
      level_b_desc: 'Học tiếng Trung khoảng 1,5 – 2 năm',

      progress_label: 'Tiến Độ',
      stim_prefix_type: 'Nhập chữ Hán tương ứng:',
      stim_prefix_pinyin: 'Nhập chữ Hán đúng theo phiên âm:',
      confirm_hint: 'Nhấn Ctrl+Enter hoặc nút để xác nhận',
      confirm_btn: 'Xác Nhận ✓',
      next_btn: 'Tiếp Theo →',

      feedback_correct: '✓ Đúng',
      feedback_incorrect: '✗ Sai',
      feedback_did_you_mean: 'Câu trả lời của bạn',

      essay_title: 'Bài Viết Ngắn',
      essay_hint_label: 'Gợi ý:',
      essay_chars: 'chữ',
      essay_min_chars: 'Tối thiểu',
      essay_time_left: 'Thời Gian Còn Lại',
      essay_time_up: 'Hết giờ!',
      essay_submit: 'Nộp Bài',
      essay_submitted: 'Đã nộp. Tiếp tục câu hỏi tiếp theo',
      essay_step_prefix: 'Bước ',
      essay_step_suffix: '',
      quiz_section_objective: 'Phần 1 · Câu hỏi khách quan',
      quiz_section_essay: 'Phần 2 · Bài viết',
      essay_topic_lead: 'Tiếp theo là phần viết: hãy chọn HAI chủ đề bạn quan tâm và viết một đoạn ngắn bằng tiếng Trung cho mỗi chủ đề. Viết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!',
      essay_topic_title: 'Hãy chọn HAI chủ đề bạn quan tâm',
      essay_topic_sub: 'Chọn đủ 2, rồi nhấn Xác nhận để bắt đầu viết',
      essay_topic_count: 'Đã chọn',
      essay_topic_confirm: 'Xác nhận và viết chủ đề đầu tiên',
      essay_topic_need2: 'Vui lòng chọn đủ 2 chủ đề',
      essay_topic_empty: 'Không còn chủ đề để chọn',

      report_title: 'Báo Cáo Chẩn Đoán',
      report_accuracy: 'Độ Chính Xác',
      report_score_summary: 'Số câu trả lời đúng',
      report_thank_you: 'Cảm ơn bạn rất nhiều vì đã dành thời gian quý báu tham gia bài kiểm tra này! \uD83D\uDE0A',
      report_detail_title: 'Chi Tiết Câu Hỏi',
      report_tag_title: 'Phân Bố Lỗi',
      report_type: 'Loại',
      report_target: 'Mục Tiêu',
      report_your: 'Câu Trả Lời',
      report_total_rt: 'Tổng TG',

      fixation_hint: 'Nhìn vào dấu thập ở giữa màn hình',

      task_complete_title: 'Hoàn Thành!',
      task_complete_desc: 'Cảm ơn bạn đã tham gia. Dữ liệu đã được lưu.',

      error_title: 'Thông Báo',
      of: '/',
    },
    ja: {
      app_title: '漢字Eライティング能力診断',
      app_subtitle: '中国語継承語学習者向け漢字認識テスト',
      select_language: 'インターフェース言語を選択',
      loading_text: '読み込み中…',
      lang_feedback: '{lang} でテストを受ける',
      lang_next: '次へ →',

      welcome_title: 'ようこそ',
      welcome_desc_line1: 'このテストは、選択問題・ピンイン入力・絵を見て書く作文で構成され、',
      welcome_desc_line2: '最後に3枚の絵に基づいて中国語で短い物語を書きます。',
      welcome_desc_line3: '所要時間は約8分です。落ち着いて取り組んでください。',
      welcome_label: '参加者のデータを区別するため、本名またはニックネーム・番号を入力してください。',
      name_placeholder: '名前またはニックネーム・番号を入力',
      start_btn: 'テスト開始',
      error_need_name: '名前またはIDを入力してください',

      level_title: 'テストレベルを選択',
      level_hint: 'あなたの学習状況に最も近いものを選んでください',
      level_a_name: 'HSK 1〜2級',
      level_a_desc: '中国語を約6か月～1年学習',
      level_b_name: 'HSK 3〜4級',
      level_b_desc: '中国語を約1.5～2年学習',

      progress_label: '進捗',
      stim_prefix_type: '対応する漢字を入力してください：',
      stim_prefix_pinyin: 'ピンインに従って正しい漢字を入力してください：',
      confirm_hint: 'Ctrl+Enterまたはボタンで確認',
      confirm_btn: '確認 ✓',
      next_btn: '次へ →',

      feedback_correct: '✓ 正解',
      feedback_incorrect: '✗ 不正解',
      feedback_did_you_mean: 'あなたの答え',

      essay_title: '作文',
      essay_hint_label: 'ヒント：',
      essay_chars: '字',
      essay_min_chars: '最低',
      essay_time_left: '残り時間',
      essay_time_up: '時間切れ！',
      essay_submit: '作文を提出',
      essay_submitted: '提出しました。次の問題へ進んでください',
      essay_step_prefix: 'ステップ ',
      essay_step_suffix: '',
      quiz_section_objective: '第一部 · 客観問題',
      quiz_section_essay: '第二部 · 作文',
      essay_topic_lead: '次は作文です：興味のある話題を「二つ」選んで、それぞれ中国語で短く書いてください。たくさん書けば書くほど嬉しいです。',
      essay_topic_title: '興味のある話題を「二つ」選んでください',
      essay_topic_sub: '2つ選んだら「決定」を押して書き始めます',
      essay_topic_count: '選択済み',
      essay_topic_confirm: '決定して最初の話題を書く',
      essay_topic_need2: '話題を2つ選んでください',
      essay_topic_empty: '選べる話題は残っていません',

      report_title: '診断レポート',
      report_accuracy: '正答率',
      report_score_summary: '正解数',
      report_thank_you: 'お忙しい中、このテストにご参加いただき、誠にありがとうございました！ \uD83D\uDE0A',
      report_detail_title: '問題詳細',
      report_tag_title: 'エラー分布',
      report_type: 'タイプ',
      report_target: '目標',
      report_your: 'あなたの回答',
      report_total_rt: '総時間',

      fixation_hint: '画面中央の十字を見てください',

      task_complete_title: 'テスト完了！',
      task_complete_desc: 'ご参加ありがとうございます。データは保存されました。',

      error_title: 'お知らせ',
      of: '/',
    },
    ko: {
      app_title: '한자 E-쓰기 능력 진단',
      app_subtitle: '중국어 계승어 학습자 한자 인식 테스트',
      select_language: '인터페이스 언어 선택',
      loading_text: '불러오는 중…',
      lang_feedback: '{lang}로 테스트하기',
      lang_next: '다음 →',

      welcome_title: '환영합니다',
      welcome_desc_line1: '이 테스트는 객관식, 병음 입력, 그림 보고 쓰기 작문으로 구성되며,',
      welcome_desc_line2: '마지막에 세 장의 그림을 보고 중국어로 짧은 이야기를 씁니다.',
      welcome_desc_line3: '약 8분 정도 걸립니다. 차분히 임해 주세요.',
      welcome_label: '참가자 데이터를 구분하기 위해 실명 또는 닉네임/코드를 입력해 주세요.',
      name_placeholder: '이름 또는 닉네임/코드 입력',
      start_btn: '테스트 시작',
      error_need_name: '이름 또는 ID를 입력하세요',

      level_title: '테스트 레벨 선택',
      level_hint: '본인의 학습 상황과 가장 가까운 항목을 선택하세요',
      level_a_name: 'HSK 1-2급',
      level_a_desc: '중국어 학습 약 6개월 ~ 1년',
      level_b_name: 'HSK 3-4급',
      level_b_desc: '중국어 학습 약 1.5 ~ 2년',

      progress_label: '진행률',
      stim_prefix_type: '해당 한자를 입력하세요:',
      stim_prefix_pinyin: '병음에 따라 올바른 한자를 입력하세요:',
      confirm_hint: 'Ctrl+Enter 또는 버튼을 눌러 확인',
      confirm_btn: '확인 ✓',
      next_btn: '다음 →',

      feedback_correct: '✓ 정답',
      feedback_incorrect: '✗ 오답',
      feedback_did_you_mean: '당신의 답',

      essay_title: '작문',
      essay_hint_label: '힌트:',
      essay_chars: '자',
      essay_min_chars: '최소',
      essay_time_left: '남은 시간',
      essay_time_up: '시간 종료!',
      essay_submit: '작문 제출',
      essay_submitted: '제출 완료. 다음 문제로 계속하세요',
      essay_step_prefix: '단계 ',
      essay_step_suffix: '',
      quiz_section_objective: '제1부 · 객관식 문제',
      quiz_section_essay: '제2부 · 작문',
      essay_topic_lead: '다음은 작문입니다: 관심 있는 주제를 \'두 개\' 선택하고, 각각 중국어로 짧게 써 보세요. 많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!',
      essay_topic_title: '관심 있는 주제를 \'두 개\' 선택하세요',
      essay_topic_sub: '2개를 선택한 후 \'확인\'을 눌러 쓰기 시작',
      essay_topic_count: '선택됨',
      essay_topic_confirm: '확인 후 첫 번째 주제 쓰기',
      essay_topic_need2: '주제를 2개 선택하세요',
      essay_topic_empty: '선택할 주제가 없습니다',

      report_title: '진단 보고서',
      report_accuracy: '정확도',
      report_score_summary: '맞힌 문제 수',
      report_thank_you: '소중한 시간을 내어 이 테스트에 참여해 주셔서 정말 감사합니다! \uD83D\uDE0A',
      report_detail_title: '문제 상세',
      report_tag_title: '오류 분포',
      report_type: '유형',
      report_target: '목표',
      report_your: '답안',
      report_total_rt: '총 시간',

      fixation_hint: '화면 중앙의 십자 표시를 보세요',

      task_complete_title: '테스트 완료!',
      task_complete_desc: '참여해 주셔서 감사합니다. 데이터가 저장되었습니다.',

      error_title: '알림',
      of: '/',
    },
  };

  // ── State ───────────────────────────────────────────────
  let currentLang = 'zh';

  // ── Public API ──────────────────────────────────────────
  NS.i18n = {
    /** Get list of supported languages */
    getLanguages: () => LANGS,

    /** Get current language code */
    getLang: () => currentLang,

    /** Set language */
    setLang: (code) => {
      const lang = LANGS.find((l) => l.code === code);
      if (lang) {
        currentLang = code;
        document.documentElement.lang = code;
      }
    },

    /** Translate a key */
    t: (key) => {
      const langDict = DICT[currentLang];
      if (!langDict) return DICT.zh[key] || key;
      return langDict[key] || DICT.zh[key] || key;
    },

    /** Get i18n value from a JSON field (e.g., question prompts) */
    get: (obj, key) => {
      if (!obj) return '';
      if (typeof obj === 'string') return obj;
      return obj[currentLang] || obj.zh || obj.en || Object.values(obj)[0] || '';
    },

    /** Apply i18n to all [data-i18n] elements */
    apply: () => {
      document.querySelectorAll('[data-i18n]').forEach((el) => {
        const key = el.getAttribute('data-i18n');
        const text = DICT[currentLang]?.[key] || key;
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
          el.placeholder = text;
        } else {
          el.textContent = text;
        }
      });
    },
  };
})(window.CHLL);
