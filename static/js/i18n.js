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
      welcome_desc_line1: '非常感谢您能参加这个小测试！',
      welcome_desc_line2: '这是一个关于拼音输入时汉字辨认效率的小测试。',
      welcome_desc_line3: '测试大约需要 5 分钟，请在答题期间保持专注。',
      welcome_label: '请填写您的真实姓名或昵称/代号，以便我们区分不同测试者的数据。',
      name_placeholder: '请输入姓名或昵称/代号',
      start_btn: '开始测试',
      error_need_name: '请输入姓名或编号',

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
      welcome_desc_line1: 'Thank you very much for taking part in this short test!',
      welcome_desc_line2: 'This test looks at how efficiently you recognize Chinese characters while typing with pinyin.',
      welcome_desc_line3: 'The test takes about 5 minutes. Please stay focused while answering.',
      welcome_label: 'Please enter your real name or a nickname/code, so we can tell different participants\u2019 data apart.',
      name_placeholder: 'Enter your name or nickname/code',
      start_btn: 'Start Test',
      error_need_name: 'Please enter your name or ID',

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
      welcome_desc_line1: 'Cảm ơn bạn rất nhiều vì đã tham gia bài kiểm tra ngắn này!',
      welcome_desc_line2: 'Bài kiểm tra này đánh giá hiệu quả nhận diện chữ Hán khi bạn gõ bằng pinyin.',
      welcome_desc_line3: 'Bài kiểm tra kéo dài khoảng 5 phút. Vui lòng tập trung trong khi trả lời.',
      welcome_label: 'Vui lòng nhập tên thật hoặc biệt danh/mã số của bạn để chúng tôi phân biệt dữ liệu giữa các người tham gia.',
      name_placeholder: 'Nhập tên hoặc biệt danh/mã số',
      start_btn: 'Bắt Đầu',
      error_need_name: 'Vui lòng nhập tên hoặc mã số',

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
      welcome_desc_line1: 'この短いテストに参加していただき、ありがとうございます！',
      welcome_desc_line2: 'このテストは、ピンイン入力時に漢字をどれだけ効率よく認識できるかを調べるものです。',
      welcome_desc_line3: 'テストは約5分かかります。回答中は集中してお願いします。',
      welcome_label: '参加者のデータを区別するため、本名またはニックネーム・番号を入力してください。',
      name_placeholder: '名前またはニックネーム・番号を入力',
      start_btn: 'テスト開始',
      error_need_name: '名前またはIDを入力してください',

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
      welcome_desc_line1: '이 짧은 테스트에 참여해 주셔서 정말 감사합니다!',
      welcome_desc_line2: '이 테스트는 병음 입력 시 한자를 얼마나 효율적으로 인식하는지 알아보는 것입니다.',
      welcome_desc_line3: '테스트는 약 5분 정도 소요됩니다. 답변하는 동안 집중해 주세요.',
      welcome_label: '참가자 데이터를 구분하기 위해 실명 또는 닉네임/코드를 입력해 주세요.',
      name_placeholder: '이름 또는 닉네임/코드 입력',
      start_btn: '테스트 시작',
      error_need_name: '이름 또는 ID를 입력하세요',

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
