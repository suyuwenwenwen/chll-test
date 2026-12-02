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
  // 只保留实际渲染的键；不再使用的旧键（诊断报告、看图写话、计时等）已删除。
  const DICT = {
    zh: {
      app_title: '汉字电写能力诊断',
      app_subtitle: 'Chinese Character E-Writing Diagnostic · CHLLs',
      select_language: '请选择界面语言',
      loading_text: '正在加载…',
      lang_feedback: '选择 {lang} 进行测试',

      welcome_title: '欢迎参加测试',
      welcome_desc_line1: '本测试包含选择题和拼音输入题，',
      welcome_desc_line2: '最后请你从几个话题中选择两个，用中文写一写自己的想法。',
      welcome_desc_line3: '请按自己的节奏作答，不用着急。',
      start_btn: '开始测试',

      level_title: '请选择您的测试级别',
      level_hint: '请选择与您学习情况最接近的一项',
      level_a_name: 'HSK 1-2 级',
      level_a_desc: '学习中文约 6 个月 ～ 1 年',
      level_b_name: 'HSK 3-4 级',
      level_b_desc: '学习中文约 1.5 ～ 2 年',

      progress_label: '进度',
      confirm_hint: '按 Ctrl+Enter 或点击按钮确认提交',
      need_answer: '请先作答再继续',
      confirm_btn: '确认提交 ✓',
      next_btn: '下一题 →',

      essay_hint_label: '提示词：',
      essay_chars: '字',
      essay_submit: '提交作文',
      essay_submitted: '已提交，请继续下一题',
      quiz_section_objective: '一、客观题',
      quiz_section_essay: '二、作文题',
      essay_topic_lead: '接下来是作文题：请选择两个你感兴趣的话题，用中文写一写。写得越多越好，我们很想知道你的想法！',
      essay_topic_title: '请选择两个感兴趣的话题',
      essay_topic_count: '已选',
      essay_topic_confirm: '确定，开始写第一个话题',
      essay_topic_need2: '请选满 2 个话题',

      report_thank_you: '非常感谢您抽出宝贵时间参加这个测试！😊',

      task_complete_title: '测试完成！',
      task_complete_desc: '感谢您的参与，所有数据已保存。',

      // ── 账户（邀请码登录） ──
      login_title: '输入邀请码',
      login_hint: '输入研究者发给你的邀请码',
      login_placeholder: '例如 S001',
      login_btn: '进入',
      login_back: '返回',
      login_invalid: '邀请码无效，请检查后重试',
      login_too_many: '尝试次数过多，请 10 分钟后再试',
      login_network: '网络连接失败，请稍后重试',
      account_title: '我的账户',
      account_hello: '你好，{name}',
      account_code_line: '邀请码：{code}',
      account_no_name: '（未设置昵称）',
      account_name_label: '昵称',
      account_save: '保存',
      account_setup_hint: '请先设置昵称，测试结果会记在这个名字下。',
      account_tests_title: '我的测试记录',
      account_no_test: '还没有测试记录。点下面的「开始测试」做一次吧。',
      account_answered: '完成题目',
      account_correct: '答对',
      account_start_test: '开始测试',
      account_practice: '练习',
      account_practice_soon: '即将开放',
      account_logout: '退出登录',
      account_back: '返回首页',
      report_back_account: '回到我的账户',

      of: '/',
    },
    en: {
      app_title: 'Chinese Character E-Writing Diagnostic',
      app_subtitle: 'Heritage Learner Character Recognition Test',
      select_language: 'Select Interface Language',
      loading_text: 'Loading…',
      lang_feedback: 'Take the test in {lang}',

      welcome_title: 'Welcome',
      welcome_desc_line1: 'This test includes multiple-choice questions and pinyin typing,',
      welcome_desc_line2: 'and ends with a short essay: pick two topics and write in Chinese.',
      welcome_desc_line3: 'Please answer at your own pace — no need to rush.',
      start_btn: 'Start Test',

      level_title: 'Select Your Test Level',
      level_hint: 'Choose the option closest to your learning situation',
      level_a_name: 'HSK Levels 1–2',
      level_a_desc: 'Learned Chinese for about 6 months – 1 year',
      level_b_name: 'HSK Levels 3–4',
      level_b_desc: 'Learned Chinese for about 1.5 – 2 years',

      progress_label: 'Progress',
      confirm_hint: 'Press Ctrl+Enter or click the button to confirm',
      need_answer: 'Please answer first',
      confirm_btn: 'Confirm ✓',
      next_btn: 'Next →',

      essay_hint_label: 'Hints:',
      essay_chars: 'chars',
      essay_submit: 'Submit Essay',
      essay_submitted: 'Submitted. Continue to the next question',
      quiz_section_objective: 'Part 1 · Objective Questions',
      quiz_section_essay: 'Part 2 · Essay Writing',
      essay_topic_lead: 'Now for the essay section: choose TWO topics that interest you and write a short piece in Chinese for each. The more you write, the better — we would love to hear your thoughts!',
      essay_topic_title: 'Choose TWO topics you are interested in',
      essay_topic_count: 'Selected',
      essay_topic_confirm: 'Confirm & write the first one',
      essay_topic_need2: 'Please select 2 topics',

      report_thank_you: 'Thank you so much for taking the time to take this test! \uD83D\uDE0A',

      task_complete_title: 'Test Complete!',
      task_complete_desc: 'Thank you for participating. All data has been saved.',

      // ── Account (invite code) ──
      login_title: 'Enter Invite Code',
      login_hint: 'Enter the code from the researcher',
      login_placeholder: 'e.g. S001',
      login_btn: 'Continue',
      login_back: 'Back',
      login_invalid: 'Invalid code. Please check and try again.',
      login_too_many: 'Too many attempts. Try again in 10 minutes.',
      login_network: 'Network error. Please try again later.',
      account_title: 'My Account',
      account_hello: 'Hello, {name}',
      account_code_line: 'Invite code: {code}',
      account_no_name: '(no nickname yet)',
      account_name_label: 'Nickname',
      account_save: 'Save',
      account_setup_hint: 'Please set a nickname first — your test results will be saved under this name.',
      account_tests_title: 'My Test Records',
      account_no_test: 'No test yet. Tap "Start test" below to take one.',
      account_answered: 'Answered',
      account_correct: 'Correct',
      account_start_test: 'Start test',
      account_practice: 'Practice',
      account_practice_soon: 'coming soon',
      account_logout: 'Sign out',
      account_back: 'Back to home',
      report_back_account: 'Back to my account',

      of: '/',
    },
    vi: {
      app_title: 'Chẩn Đoán Nhập Chữ Hán',
      app_subtitle: 'Kiểm Tra Nhận Diện Chữ Hán · CHLLs',
      select_language: 'Chọn Ngôn Ngữ Giao Diện',
      loading_text: 'Đang tải…',
      lang_feedback: 'Làm bài kiểm tra bằng {lang}',

      welcome_title: 'Chào Mừng',
      welcome_desc_line1: 'Bài kiểm tra gồm câu hỏi trắc nghiệm và gõ pinyin,',
      welcome_desc_line2: 'cuối cùng bạn chọn hai chủ đề và viết một đoạn ngắn bằng tiếng Trung.',
      welcome_desc_line3: 'Hãy làm bài theo nhịp độ của bạn, không cần vội.',
      start_btn: 'Bắt Đầu',

      level_title: 'Chọn Cấp Độ Bài Kiểm Tra',
      level_hint: 'Chọn mục gần nhất với tình hình học tập của bạn',
      level_a_name: 'HSK cấp 1-2',
      level_a_desc: 'Học tiếng Trung khoảng 6 tháng – 1 năm',
      level_b_name: 'HSK cấp 3-4',
      level_b_desc: 'Học tiếng Trung khoảng 1,5 – 2 năm',

      progress_label: 'Tiến Độ',
      confirm_hint: 'Nhấn Ctrl+Enter hoặc nút để xác nhận',
      need_answer: 'Vui lòng trả lời trước',
      confirm_btn: 'Xác Nhận ✓',
      next_btn: 'Tiếp Theo →',

      essay_hint_label: 'Gợi ý:',
      essay_chars: 'chữ',
      essay_submit: 'Nộp Bài',
      essay_submitted: 'Đã nộp. Tiếp tục câu hỏi tiếp theo',
      quiz_section_objective: 'Phần 1 · Câu hỏi khách quan',
      quiz_section_essay: 'Phần 2 · Bài viết',
      essay_topic_lead: 'Tiếp theo là phần viết: hãy chọn HAI chủ đề bạn quan tâm và viết một đoạn ngắn bằng tiếng Trung cho mỗi chủ đề. Viết càng nhiều càng tốt, chúng tôi rất muốn biết suy nghĩ của bạn!',
      essay_topic_title: 'Hãy chọn HAI chủ đề bạn quan tâm',
      essay_topic_count: 'Đã chọn',
      essay_topic_confirm: 'Xác nhận và viết chủ đề đầu tiên',
      essay_topic_need2: 'Vui lòng chọn đủ 2 chủ đề',

      report_thank_you: 'Cảm ơn bạn rất nhiều vì đã dành thời gian quý báu tham gia bài kiểm tra này! \uD83D\uDE0A',

      task_complete_title: 'Hoàn Thành!',
      task_complete_desc: 'Cảm ơn bạn đã tham gia. Dữ liệu đã được lưu.',

      // ── Tài khoản (mã mời) ──
      login_title: 'Nhập mã mời',
      login_hint: 'Nhập mã do người nghiên cứu cấp',
      login_placeholder: 'Ví dụ S001',
      login_btn: 'Tiếp tục',
      login_back: 'Quay lại',
      login_invalid: 'Mã không hợp lệ. Vui lòng kiểm tra lại.',
      login_too_many: 'Thử quá nhiều lần. Vui lòng thử lại sau 10 phút.',
      login_network: 'Lỗi kết nối. Vui lòng thử lại sau.',
      account_title: 'Tài khoản của tôi',
      account_hello: 'Xin chào, {name}',
      account_code_line: 'Mã mời: {code}',
      account_no_name: '(chưa đặt biệt danh)',
      account_name_label: 'Biệt danh',
      account_save: 'Lưu',
      account_setup_hint: 'Hãy đặt biệt danh trước — kết quả kiểm tra sẽ được lưu dưới tên này.',
      account_tests_title: 'Kết quả kiểm tra của tôi',
      account_no_test: 'Chưa có bài kiểm tra nào. Nhấn "Bắt đầu kiểm tra" bên dưới để làm bài.',
      account_answered: 'Số câu đã làm',
      account_correct: 'Số câu đúng',
      account_start_test: 'Bắt đầu kiểm tra',
      account_practice: 'Luyện tập',
      account_practice_soon: 'sắp ra mắt',
      account_logout: 'Đăng xuất',
      account_back: 'Về trang chủ',
      report_back_account: 'Về tài khoản của tôi',

      of: '/',
    },
    ja: {
      app_title: '漢字Eライティング能力診断',
      app_subtitle: '中国語継承語学習者向け漢字認識テスト',
      select_language: 'インターフェース言語を選択',
      loading_text: '読み込み中…',
      lang_feedback: '{lang} でテストを受ける',

      welcome_title: 'ようこそ',
      welcome_desc_line1: 'このテストは選択問題とピンイン入力からなり、',
      welcome_desc_line2: '最後に2つの話題を選んで中国語で短い作文を書きます。',
      welcome_desc_line3: 'ご自分のペースで、急がずに取り組んでください。',
      start_btn: 'テスト開始',

      level_title: 'テストレベルを選択',
      level_hint: 'あなたの学習状況に最も近いものを選んでください',
      level_a_name: 'HSK 1〜2級',
      level_a_desc: '中国語を約6か月～1年学習',
      level_b_name: 'HSK 3〜4級',
      level_b_desc: '中国語を約1.5～2年学習',

      progress_label: '進捗',
      confirm_hint: 'Ctrl+Enterまたはボタンで確認',
      need_answer: '先に回答してください',
      confirm_btn: '確認 ✓',
      next_btn: '次へ →',

      essay_hint_label: 'ヒント：',
      essay_chars: '字',
      essay_submit: '作文を提出',
      essay_submitted: '提出しました。次の問題へ進んでください',
      quiz_section_objective: '第一部 · 客観問題',
      quiz_section_essay: '第二部 · 作文',
      essay_topic_lead: '次は作文です：興味のある話題を「二つ」選んで、それぞれ中国語で書いてください。たくさん書けば書くほど嬉しいです。',
      essay_topic_title: '興味のある話題を「二つ」選んでください',
      essay_topic_count: '選択済み',
      essay_topic_confirm: '決定して最初の話題を書く',
      essay_topic_need2: '話題を2つ選んでください',

      report_thank_you: 'お忙しい中、このテストにご参加いただき、誠にありがとうございました！ \uD83D\uDE0A',

      task_complete_title: 'テスト完了！',
      task_complete_desc: 'ご参加ありがとうございます。データは保存されました。',

      // ── アカウント（招待コード） ──
      login_title: '招待コードを入力',
      login_hint: '研究者から受け取ったコードを入力してください',
      login_placeholder: '例：S001',
      login_btn: '進む',
      login_back: '戻る',
      login_invalid: 'コードが無効です。確認してもう一度お試しください。',
      login_too_many: '試行回数が多すぎます。10分後にもう一度お試しください。',
      login_network: '通信エラーです。しばらくしてからお試しください。',
      account_title: 'マイアカウント',
      account_hello: 'こんにちは、{name} さん',
      account_code_line: '招待コード：{code}',
      account_no_name: '（ニックネーム未設定）',
      account_name_label: 'ニックネーム',
      account_save: '保存',
      account_setup_hint: '先にニックネームを設定してください。テスト結果はこの名前で保存されます。',
      account_tests_title: 'テスト記録',
      account_no_test: 'まだテスト記録がありません。下の「テストを開始」からどうぞ。',
      account_answered: '解答数',
      account_correct: '正解数',
      account_start_test: 'テストを開始',
      account_practice: '練習',
      account_practice_soon: '近日公開',
      account_logout: 'ログアウト',
      account_back: 'ホームに戻る',
      report_back_account: 'マイアカウントに戻る',

      of: '/',
    },
    ko: {
      app_title: '한자 E-쓰기 능력 진단',
      app_subtitle: '중국어 계승어 학습자 한자 인식 테스트',
      select_language: '인터페이스 언어 선택',
      loading_text: '불러오는 중…',
      lang_feedback: '{lang}로 테스트하기',

      welcome_title: '환영합니다',
      welcome_desc_line1: '이 테스트는 객관식 문제와 병음 입력으로 구성되며,',
      welcome_desc_line2: '마지막으로 두 개의 주제를 골라 중국어로 짧은 글을 씁니다.',
      welcome_desc_line3: '본인의 속도에 맞춰 천천히 하셔도 됩니다.',
      start_btn: '테스트 시작',

      level_title: '테스트 레벨 선택',
      level_hint: '본인의 학습 상황과 가장 가까운 항목을 선택하세요',
      level_a_name: 'HSK 1-2급',
      level_a_desc: '중국어 학습 약 6개월 ~ 1년',
      level_b_name: 'HSK 3-4급',
      level_b_desc: '중국어 학습 약 1.5 ~ 2년',

      progress_label: '진행률',
      confirm_hint: 'Ctrl+Enter 또는 버튼을 눌러 확인',
      need_answer: '먼저 답해 주세요',
      confirm_btn: '확인 ✓',
      next_btn: '다음 →',

      essay_hint_label: '힌트:',
      essay_chars: '자',
      essay_submit: '작문 제출',
      essay_submitted: '제출 완료. 다음 문제로 계속하세요',
      quiz_section_objective: '제1부 · 객관식 문제',
      quiz_section_essay: '제2부 · 작문',
      essay_topic_lead: '다음은 작문입니다: 관심 있는 주제를 \'두 개\' 선택하고, 각각 중국어로 짧게 써 보세요. 많이 쓸수록 좋습니다. 당신의 생각이 궁금해요!',
      essay_topic_title: '관심 있는 주제를 \'두 개\' 선택하세요',
      essay_topic_count: '선택됨',
      essay_topic_confirm: '확인 후 첫 번째 주제 쓰기',
      essay_topic_need2: '주제를 2개 선택하세요',

      report_thank_you: '소중한 시간을 내어 이 테스트에 참여해 주셔서 정말 감사합니다! \uD83D\uDE0A',

      task_complete_title: '테스트 완료!',
      task_complete_desc: '참여해 주셔서 감사합니다. 데이터가 저장되었습니다.',

      // ── 계정(초대 코드) ──
      login_title: '초대 코드 입력',
      login_hint: '연구자가 알려준 코드를 입력하세요',
      login_placeholder: '예: S001',
      login_btn: '계속',
      login_back: '뒤로',
      login_invalid: '코드가 올바르지 않습니다. 확인 후 다시 시도해 주세요.',
      login_too_many: '시도 횟수가 너무 많습니다. 10분 후에 다시 시도해 주세요.',
      login_network: '네트워크 오류입니다. 잠시 후 다시 시도해 주세요.',
      account_title: '내 계정',
      account_hello: '안녕하세요, {name}님',
      account_code_line: '초대 코드: {code}',
      account_no_name: '(닉네임 미설정)',
      account_name_label: '닉네임',
      account_save: '저장',
      account_setup_hint: '먼저 닉네임을 설정해 주세요. 테스트 결과는 이 이름으로 저장됩니다.',
      account_tests_title: '내 테스트 기록',
      account_no_test: '아직 테스트 기록이 없습니다. 아래 "테스트 시작"을 눌러 보세요.',
      account_answered: '푼 문항',
      account_correct: '정답',
      account_start_test: '테스트 시작',
      account_practice: '연습',
      account_practice_soon: '곧 제공',
      account_logout: '로그아웃',
      account_back: '홈으로',
      report_back_account: '내 계정으로 돌아가기',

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
    get: (obj) => {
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
