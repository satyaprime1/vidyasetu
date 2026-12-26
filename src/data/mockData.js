export const STUDENT_PROFILE = {
  name: 'Ananya Reddy',
  firstName: 'Ananya',
  grade: 'Class 8',
  school: 'ZPHS Madhapur',
  medium: 'Telugu & English',
  avatarInitials: 'AR',
  streakDays: 7,
  dailyGoalMinutes: 45,
};

export const UI_TEXT = {
  en: {
    welcomeBack: 'Welcome back, Student!',
    welcomeSub:
      'Every small lesson today builds a brighter tomorrow. Continue your Class 8 learning journey in English or తెలుగు.',
    continueLearning: 'Continue Learning',
    recommendedLessons: 'Recommended Lessons',
    weeklyActivity: 'Weekly Activity',
    subjectProgress: 'Subject-wise Progress',
    needHelp: 'Need help understanding a topic?',
    needHelpSub:
      'Ask your friendly VidyaSetu AI companion for simple step-by-step explanations in Telugu or English.',
    exploreAssistant: 'Explore Learning Assistant',
    lessonsCompleted: 'Lessons Completed',
    learningHours: 'Learning Hours',
    quizPerformance: 'Quiz Performance',
    currentStreak: 'Current Streak',
    searchPlaceholder: 'Search Class 8 lessons, topics...',
    viewAll: 'View all',
    startLesson: 'Start Lesson',
    continueBtn: 'Continue',
    reviewBtn: 'Review Lesson',
  },
  te: {
    welcomeBack: 'తిరిగి స్వాగతం, విద్యార్థి!',
    welcomeSub:
      'ఈరోజు నేర్చుకునే ప్రతి చిన్న పాఠం రేపటి ఉజ్వల భవిష్యత్తుకు పునాది. 8వ తరగతి పాఠాలను తెలుగు లేదా ఇంగ్లీషులో కొనసాగించండి.',
    continueLearning: 'నేర్చుకోవడం కొనసాగించండి',
    recommendedLessons: 'సూచించిన పాఠాలు',
    weeklyActivity: 'వారపు అభ్యాస సమయం',
    subjectProgress: 'సబ్జెక్టుల వారీగా పురోగతి',
    needHelp: 'ఏదైనా అంశాన్ని అర్థం చేసుకోవడంలో సహాయం కావాలా?',
    needHelpSub:
      'తెలుగు లేదా ఇంగ్లీషులో సులభమైన వివరణల కోసం మీ VidyaSetu AI సహాయకుడిని అడగండి.',
    exploreAssistant: 'లెర్నింగ్ అసిస్టెంట్‌ను చూడండి',
    lessonsCompleted: 'పూర్తయిన పాఠాలు',
    learningHours: 'నేర్చుకున్న గంటలు',
    quizPerformance: 'క్విజ్ పనితీరు',
    currentStreak: 'ప్రస్తుత స్ట్రీక్',
    searchPlaceholder: '8వ తరగతి పాఠాలు వెతకండి...',
    viewAll: 'అన్నీ చూడండి',
    startLesson: 'పాఠం ప్రారంభించండి',
    continueBtn: 'కొనసాగించండి',
    reviewBtn: 'మళ్ళీ చూడండి',
  },
};

export const DASHBOARD_STATS = [
  {
    id: 'lessons',
    key: 'lessonsCompleted',
    value: '18',
    subtext: '+3 this week',
    trend: '+16%',
    color: 'indigo',
  },
  {
    id: 'hours',
    key: 'learningHours',
    value: '24.5h',
    subtext: '45 min daily goal',
    trend: '+2.5h',
    color: 'violet',
  },
  {
    id: 'quiz',
    key: 'quizPerformance',
    value: '88%',
    subtext: 'Avg across 12 quizzes',
    trend: '+5%',
    color: 'green',
  },
  {
    id: 'streak',
    key: 'currentStreak',
    value: '7 Days',
    subtext: 'Personal best: 12 days',
    trend: 'Active',
    color: 'amber',
  },
];

export const LESSONS = [
  {
    id: 'math-linear-eq',
    subject: 'Mathematics',
    subjectTe: 'గణితం',
    title: 'Linear Equations in One Variable',
    titleTe: 'ఒక చరరాశిలో రేఖీయ సమీకరణాలు',
    difficulty: 'Intermediate',
    duration: '25 mins',
    progress: 72,
    status: 'in_progress',
    recommended: true,
    saved: true,
    chapter: 'Chapter 2',
    summaryEn:
      'Learn how to balance algebraic equations, transpose terms across the equals sign, and solve real-world word problems step by step.',
    summaryTe:
      'బీజగణిత సమీకరణాలను ఎలా సమతుల్యం చేయాలో, పదాలను ఎలా మార్చాలో మరియు నిజ జీవిత సమస్యలను దశలవారీగా ఎలా సాధించాలో నేర్చుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'What is a Linear Equation?',
        titleTe: 'రేఖీయ సమీకరణం అంటే ఏమిటి?',
        completed: true,
        contentEn:
          'An algebraic equation with highest power of the variable equal to 1 is called a linear equation. For example: 2x + 5 = 15.',
        contentTe:
          'చరరాశి యొక్క గరిష్ట ఘాతం 1 గా ఉండే బీజగణిత సమీకరణాన్ని రేఖీయ సమీకరణం అంటారు. ఉదాహరణకు: 2x + 5 = 15.',
      },
      {
        id: 's2',
        title: 'Transposing Terms Safely',
        titleTe: 'పదాలను పక్షాంతరం చేయడం',
        completed: true,
        contentEn:
          'When you move a positive term to the other side of "=", it becomes negative, and vice versa. Multiplication becomes division.',
        contentTe:
          '"=" గుర్తుకు అవతలి వైపుకు ధన (+) పదాన్ని తీసుకెళ్ళినప్పుడు అది ఋణ (-) పదంగా మారుతుంది. గుణకారం భాగహారంగా మారుతుంది.',
      },
      {
        id: 's3',
        title: 'Solving Word Problems',
        titleTe: 'వాక్య సమస్యలను సాధించడం',
        completed: false,
        contentEn:
          'Translate Telugu or English statements into x-equations carefully by identifying the unknown quantity first.',
        contentTe:
          'మొదట తెలియని రాశిని x గా తీసుకుని, ప్రశ్నలోని వాక్యాలను సమీకరణంగా మార్చి సాధించాలి.',
      },
    ],
  },
  {
    id: 'sci-force-pressure',
    subject: 'Science',
    subjectTe: 'సైన్స్',
    title: 'Force, Friction & Pressure',
    titleTe: 'బలం, ఘర్షణ మరియు పీడనం',
    difficulty: 'Beginner',
    duration: '20 mins',
    progress: 45,
    status: 'in_progress',
    recommended: true,
    saved: true,
    chapter: 'Chapter 1',
    summaryEn:
      'Understand pushes, pulls, contact vs non-contact forces, and why sharp knives cut better using the concept of pressure.',
    summaryTe:
      'తోయడం, లాగడం, స్పర్శా బలాలు మరియు క్షేత్ర బలాలు అలాగే పీడనం సూత్రం ఎలా పనిచేస్తుందో సులభంగా తెలుసుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Types of Forces in Daily Life',
        titleTe: 'నిత్య జీవితంలో బలాల రకాలు',
        completed: true,
        contentEn:
          'Muscular force and friction are contact forces; gravitational, magnetic, and electrostatic forces act from a distance.',
        contentTe:
          'కండర బలం, ఘర్షణ బలం స్పర్శా బలాలు; గురుత్వాకర్షణ, అయస్కాంత బలాలు దూరం నుండే పనిచేస్తాయి.',
      },
      {
        id: 's2',
        title: 'Pressure = Force / Area',
        titleTe: 'పీడనం = బలం / వైశాల్యం',
        completed: false,
        contentEn:
          'Smaller contact area creates higher pressure for the same force. That is why school bag straps are made wide!',
        contentTe:
          'వైశాల్యం తక్కువగా ఉంటే అదే బలానికి పీడనం ఎక్కువగా ఉంటుంది. అందుకే స్కూల్ బ్యాగ్ పట్టీలు వెడల్పుగా ఉంటాయి!',
      },
    ],
  },
  {
    id: 'eng-active-passive',
    subject: 'English',
    subjectTe: 'ఇంగ్లీష్',
    title: 'Active & Passive Voice Mastery',
    titleTe: 'యాక్టివ్ & పాసివ్ వాయిస్',
    difficulty: 'Beginner',
    duration: '18 mins',
    progress: 85,
    status: 'in_progress',
    recommended: true,
    saved: false,
    chapter: 'Grammar Unit 3',
    summaryEn:
      'Master transforming sentences between active and passive voice across present, past, and future tenses with clear Telugu hints.',
    summaryTe:
      'వర్తమాన, భూత మరియు భవిష్యత్ కాలాలలో వాక్యాలను యాక్టివ్ నుండి పాసివ్ వాయిస్‌లోకి మార్చడం నేర్చుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Subject, Verb, and Object Roles',
        titleTe: 'కర్త, క్రియ మరియు కర్మ పాత్రలు',
        completed: true,
        contentEn:
          'In Active Voice, the subject performs the action ("Raju wrote a letter"). In Passive Voice, the object comes first ("A letter was written by Raju").',
        contentTe:
          'యాక్టివ్ వాయిస్‌లో కర్త ప్రధానంగా ఉంటుంది. పాసివ్ వాయిస్‌లో కర్మ (Object) ముందుగా వస్తుంది.',
      },
      {
        id: 's2',
        title: 'Tense Conversion Rules',
        titleTe: 'కాలాల మార్పు నియమాలు',
        completed: true,
        contentEn:
          'Always use the past participle (V3) form of the main verb in passive voice along with the matching "be" helper verb.',
        contentTe:
          'పాసివ్ వాయిస్‌లో ఎల్లప్పుడూ క్రియ యొక్క మూడవ రూపం (V3) మరియు తగిన సహాయక క్రియను ఉపయోగించాలి.',
      },
    ],
  },
  {
    id: 'soc-constitution',
    subject: 'Social Studies',
    subjectTe: 'సాంఘిక శాస్త్రం',
    title: 'The Indian Constitution & Rights',
    titleTe: 'భారత రాజ్యాంగం మరియు హక్కులు',
    difficulty: 'Intermediate',
    duration: '30 mins',
    progress: 0,
    status: 'not_started',
    recommended: true,
    saved: true,
    chapter: 'Civics Unit 1',
    summaryEn:
      'Explore why India needed a Constitution, key values in the Preamble, and the six Fundamental Rights of every citizen.',
    summaryTe:
      'భారతదేశానికి రాజ్యాంగం ఎందుకు అవసరమో, ప్రవేశికలోని విలువలు మరియు పౌరుల ప్రాథమిక హక్కుల గురించి తెలుసుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Why Do We Need a Constitution?',
        titleTe: 'మనకు రాజ్యాంగం ఎందుకు అవసరం?',
        completed: false,
        contentEn:
          'A Constitution lays down the fundamental rules that protect citizens, limit misuse of power, and uphold equality.',
        contentTe:
          'రాజ్యాంగం పౌరుల హక్కులను కాపాడుతుంది, అధికార దుర్వినియోగాన్ని అడ్డుకుంటుంది మరియు సమానత్వాన్ని కాపాడుతుంది.',
      },
    ],
  },
  {
    id: 'math-mensuration',
    subject: 'Mathematics',
    subjectTe: 'గణితం',
    title: 'Area of Trapezium & Polygons',
    titleTe: 'ట్రెపీజియం మరియు బహుభుజుల వైశాల్యం',
    difficulty: 'Advanced',
    duration: '35 mins',
    progress: 100,
    status: 'completed',
    recommended: false,
    saved: false,
    chapter: 'Chapter 9',
    summaryEn:
      'Derive and apply formulas for area of trapeziums, rhombuses, and irregular polygons by splitting them into triangles.',
    summaryTe:
      'ట్రెపీజియం, రాంబస్ మరియు బహుభుజుల వైశాల్య సూత్రాలను సులభంగా గుర్తుపెట్టుకుని లెక్కలు చేయండి.',
    sections: [
      {
        id: 's1',
        title: 'Area of a Trapezium Formula',
        titleTe: 'ట్రెపీజియం వైశాల్య సూత్రం',
        completed: true,
        contentEn: 'Area = ½ × h × (a + b), where a and b are parallel sides and h is the height.',
        contentTe: 'వైశాల్యం = ½ × h × (a + b), ఇక్కడ a మరియు b సమాంతర భుజాలు, h ఎత్తు.',
      },
    ],
  },
  {
    id: 'sci-cell-structure',
    subject: 'Science',
    subjectTe: 'సైన్స్',
    title: 'Cell: The Basic Unit of Life',
    titleTe: 'కణం – జీవుల మౌలిక ప్రమాణం',
    difficulty: 'Beginner',
    duration: '22 mins',
    progress: 100,
    status: 'completed',
    recommended: false,
    saved: true,
    chapter: 'Chapter 2',
    summaryEn:
      'Compare plant and animal cells, understand organelles like nucleus and mitochondria, and learn how Robert Hooke discovered cells.',
    summaryTe:
      'మొక్కల కణం మరియు జంతు కణం మధ్య తేడాలను, కేంద్రకం మరియు మైటోకాండ్రియా వంటి కణాంగాల విధులను తెలుసుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Plant Cell vs Animal Cell',
        titleTe: 'మొక్కల కణం vs జంతు కణం',
        completed: true,
        contentEn:
          'Plant cells have a rigid cell wall and chloroplasts for photosynthesis, which animal cells do not have.',
        contentTe:
          'మొక్కల కణంలో కణకవచం మరియు హరితరేణువులు ఉంటాయి, ఇవి జంతు కణాలలో ఉండవు.',
      },
    ],
  },
  {
    id: 'soc-minerals',
    subject: 'Social Studies',
    subjectTe: 'సాంఘిక శాస్త్రం',
    title: 'Mineral & Power Resources',
    titleTe: 'ఖనిజ మరియు శక్తి వనరులు',
    difficulty: 'Intermediate',
    duration: '24 mins',
    progress: 0,
    status: 'not_started',
    recommended: false,
    saved: false,
    chapter: 'Geography Unit 3',
    summaryEn:
      'Discover metallic and non-metallic minerals, coal and solar energy in Telangana & India, and sustainable conservation.',
    summaryTe:
      'లోహ మరియు అలోహ ఖనిజాలు, బొగ్గు మరియు సౌరశక్తి వనరులు మరియు వాటి సంరక్షణ గురించి నేర్చుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Conventional vs Non-Conventional Energy',
        titleTe: 'సాంప్రదాయ మరియు సాంప్రదాయేతర శక్తి వనరులు',
        completed: false,
        contentEn:
          'Solar, wind, and tidal energy are renewable and eco-friendly alternatives to coal and petroleum.',
        contentTe:
          'సౌర, పవన మరియు అలల శక్తి పునరుత్పాదక మరియు పర్యావరణ అనుకూలమైన శక్తి వనరులు.',
      },
    ],
  },
  {
    id: 'eng-comprehension',
    subject: 'English',
    subjectTe: 'ఇంగ్లీష్',
    title: 'Reading Comprehension & Vocabulary',
    titleTe: 'పఠన అవగాహన మరియు పదజాలం',
    difficulty: 'Beginner',
    duration: '15 mins',
    progress: 100,
    status: 'completed',
    recommended: false,
    saved: false,
    chapter: 'Reading Unit 2',
    summaryEn:
      'Build fast reading strategies, infer word meanings from context, and answer inference questions with confidence.',
    summaryTe:
      'పేరాను వేగంగా చదివి అర్థం చేసుకోవడం మరియు సందర్భం ప్రకారం కొత్త పదాల అర్థాలను గుర్తించడం నేర్చుకోండి.',
    sections: [
      {
        id: 's1',
        title: 'Finding the Main Idea',
        titleTe: 'ప్రధాన ఆలోచనను గుర్తించడం',
        completed: true,
        contentEn:
          'Read the first and last sentences of each paragraph to quickly capture the core message.',
        contentTe:
          'ప్రతి పేరాలోని మొదటి మరియు చివరి వాక్యాలను చదవడం ద్వారా ప్రధాన ఉద్దేశ్యాన్ని సులభంగా గుర్తించవచ్చు.',
      },
    ],
  },
];

export const WEEKLY_ACTIVITY = [
  { day: 'Mon', minutes: 35 },
  { day: 'Tue', minutes: 50 },
  { day: 'Wed', minutes: 40 },
  { day: 'Thu', minutes: 65 },
  { day: 'Fri', minutes: 45 },
  { day: 'Sat', minutes: 75 },
  { day: 'Sun', minutes: 55 },
];

export const SUBJECT_PROGRESS = [
  { subject: 'Mathematics', subjectTe: 'గణితం', percent: 78, color: '#4338CA', lessonsDone: '6 / 8' },
  { subject: 'Science', subjectTe: 'సైన్స్', percent: 65, color: '#8B5CF6', lessonsDone: '5 / 8' },
  { subject: 'English', subjectTe: 'ఇంగ్లీష్', percent: 88, color: '#16A34A', lessonsDone: '4 / 5' },
  { subject: 'Social Studies', subjectTe: 'సాంఘిక శాస్త్రం', percent: 54, color: '#6366F1', lessonsDone: '3 / 6' },
];

export const QUIZZES = [
  {
    id: 'quiz-math-1',
    title: 'Linear Equations Quick Check',
    titleTe: 'రేఖీయ సమీకరణాల క్విజ్',
    subject: 'Mathematics',
    duration: '8 mins',
    bestScore: '90%',
    questions: [
      {
        id: 'q1',
        question: 'Solve for x: 3x - 7 = 14',
        questionTe: 'x విలువను కనుగొనండి: 3x - 7 = 14',
        options: ['x = 5', 'x = 7', 'x = 9', 'x = 21'],
        correctIndex: 1,
        explanation: 'Add 7 to both sides: 3x = 21. Divide by 3: x = 7. (3x = 14 + 7 = 21 → x = 7)',
      },
      {
        id: 'q2',
        question: 'What is the highest power of the variable in a linear equation?',
        questionTe: 'రేఖీయ సమీకరణంలో చరరాశి యొక్క గరిష్ట ఘాతం ఎంత?',
        options: ['0', '1', '2', '3'],
        correctIndex: 1,
        explanation: 'A linear equation always has degree 1 (highest power = 1).',
      },
      {
        id: 'q3',
        question: 'If 5x = 35, what is the value of 2x + 1?',
        questionTe: '5x = 35 అయితే, 2x + 1 విలువ ఎంత?',
        options: ['12', '14', '15', '17'],
        correctIndex: 2,
        explanation: 'From 5x = 35, x = 7. Substituting x = 7 gives 2(7) + 1 = 15.',
      },
    ],
  },
  {
    id: 'quiz-sci-1',
    title: 'Force & Pressure Challenge',
    titleTe: 'బలం మరియు పీడనం క్విజ్',
    subject: 'Science',
    duration: '6 mins',
    bestScore: '85%',
    questions: [
      {
        id: 'q1',
        question: 'Which of the following is a non-contact force?',
        questionTe: 'కింది వాటిలో స్పర్శేతర బలం ఏది?',
        options: ['Muscular force', 'Frictional force', 'Magnetic force', 'Normal force'],
        correctIndex: 2,
        explanation: 'Magnetic force acts without physical contact between objects.',
      },
      {
        id: 'q2',
        question: 'What is the SI unit of Pressure?',
        questionTe: 'పీడనం యొక్క SI ప్రమాణం ఏమిటి?',
        options: ['Newton', 'Pascal', 'Joule', 'Watt'],
        correctIndex: 1,
        explanation: 'Pressure = Force / Area, measured in N/m² which is called Pascal (Pa).',
      },
    ],
  },
  {
    id: 'quiz-eng-1',
    title: 'Active & Passive Voice Practice',
    titleTe: 'యాక్టివ్ & పాసివ్ వాయిస్ అభ్యాసం',
    subject: 'English',
    duration: '5 mins',
    bestScore: '92%',
    questions: [
      {
        id: 'q1',
        question: 'Change to Passive Voice: "Sita sings a song."',
        questionTe: 'పాసివ్ వాయిస్‌లోకి మార్చండి: "Sita sings a song."',
        options: [
          'A song was sung by Sita.',
          'A song is sung by Sita.',
          'A song is singing by Sita.',
          'Sita is sung a song.',
        ],
        correctIndex: 1,
        explanation: 'Simple present active ("sings") becomes "is + V3 (sung)" in passive voice.',
      },
      {
        id: 'q2',
        question: 'Which verb form is always used in Passive Voice?',
        questionTe: 'పాసివ్ వాయిస్‌లో ఎల్లప్పుడూ ఏ క్రియ రూపాన్ని ఉపయోగిస్తారు?',
        options: ['V1 (Base)', 'V2 (Past)', 'V3 (Past Participle)', 'V-ing'],
        correctIndex: 2,
        explanation: 'Passive voice always uses the V3 (past participle) form of the main verb.',
      },
    ],
  },
];

export const INITIAL_AI_MESSAGES = [
  {
    id: 'm1',
    sender: 'ai',
    text: 'నమస్కారం Ananya! 👋 I am VidyaSetu AI, your friendly Class 8 learning companion. Ask me any doubt in English or తెలుగు!',
    time: '10:00 AM',
  },
  {
    id: 'm2',
    sender: 'student',
    text: 'Can you explain why school bags have wide straps in Telugu?',
    time: '10:01 AM',
  },
  {
    id: 'm3',
    sender: 'ai',
    text: 'తప్పకుండా! (Sure!) 💡\n\nపీడనం (Pressure) = బలం (Force) ÷ వైశాల్యం (Area).\n\nస్కూల్ బ్యాగ్ పట్టీలు వెడల్పుగా ఉండటం వల్ల భుజంపై పడే వైశాల్యం (Area) పెరుగుతుంది. వైశాల్యం పెరిగినప్పుడు భుజంపై పడే పీడనం తగ్గుతుంది, కాబట్టి బ్యాగ్ బరువు తక్కువగా అనిపిస్తుంది!',
    time: '10:01 AM',
  },
];

export const SAMPLE_AI_PROMPTS = [
  {
    label: 'Explain Linear Equations in తెలుగు',
    reply:
      'రేఖీయ సమీకరణం అంటే చరరాశి (x) యొక్క ఘాతం 1 గా ఉండే సమీకరణం. ఉదాహరణ: x + 4 = 10 అయితే, +4 ను అవతలికి పంపితే x = 10 - 4 = 6 అవుతుంది!',
  },
  {
    label: 'Difference between Plant & Animal Cell',
    reply:
      'Plant cells have a rigid Cell Wall and Chloroplasts (for photosynthesis), whereas Animal cells do not have a cell wall or chloroplasts. Both have a nucleus and cytoplasm!',
  },
  {
    label: 'Active to Passive Voice tip',
    reply:
      'Remember 3 easy steps: (1) Move Object to the front, (2) Add "is/am/are/was/were" + V3 verb, (3) Add "by + Subject". Example: "Raju eats an apple" → "An apple is eaten by Raju."',
  },
  {
    label: 'Why do we need a Constitution?',
    reply:
      'మన దేశంలో అందరికీ సమాన హక్కులు ఉండటానికి, ప్రభుత్వం నియమాల ప్రకారం పనిచేయడానికి రాజ్యాంగం (Constitution) చాలా అవసరం.',
  },
];

export const NOTIFICATIONS = [
  {
    id: 'n1',
    title: '7-Day Learning Streak! 🔥',
    desc: 'You completed at least 30 mins of study every day this week.',
    time: '2h ago',
    unread: true,
  },
  {
    id: 'n2',
    title: 'New Class 8 Science Lesson',
    desc: 'Sound & Light waves interactive summary is now ready.',
    time: 'Yesterday',
    unread: true,
  },
  {
    id: 'n3',
    title: 'Quiz Score: 90%',
    desc: 'Great job on Linear Equations Quick Check!',
    time: '2 days ago',
    unread: false,
  },
];

export const ACHIEVEMENTS = [
  { id: 'a1', title: '7-Day Streak', desc: 'Studied 7 days in a row', earned: true },
  { id: 'a2', title: 'Math Explorer', desc: 'Completed 5+ Math lessons', earned: true },
  { id: 'a3', title: 'Bilingual Learner', desc: 'Read lessons in Telugu & English', earned: true },
  { id: 'a4', title: 'Quiz Champion', desc: 'Score 90%+ on 5 quizzes', earned: false },
];
