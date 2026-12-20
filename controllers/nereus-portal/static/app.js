// The portal's first slice (spec 0008): sign in with the authentication reef's issuer (Authorization Code with PKCE,
// oidc-client-ts), show who is signed in from GET /v1/me, sign out (RP-initiated logout). Tokens live in memory only.
// The screens of other reefs (ADR 0022, #1105): a screen per item GET /v1/screens names, loaded by screens.js; the
// navigation of Material 3 (#1838): the home screen, the instance's status (#740, status.js), and one destination per
// reef, its screens as primary tabs; the account opens from the avatar in the top app bar.
// Every text reaches the page through textContent, never as HTML.
"use strict";

const TEXTS = {
  en: {
    loading: "Loading…",
    start: "Sign in with your account to continue.",
    signin: "Sign in",
    groups: "Groups",
    signout: "Sign out",
    signedOut: "You signed out",
    signinAgain: "Sign in again",
    signinEnded: "Your sign-in ended",
    failed: "Something went wrong",
    accountDisabled: "Your account is disabled",
    retry: "Try again",
    menu: "Menu",
    main: "Main",
    status: "Status",
    account: "Account",
    settings: "Settings",
    profile: "Your profile",
    menuFold: "Fold the menu to a rail",
    menuPin: "Pin the menu open",
    close: "Close",
    access: "Access",
    role: "Role",
    admin: "Platform administrator",
    noGroup: "No group",
    session: "Session",
    signedInWith: "Signed in with",
    issuerOnly: "The instance's login",
    instance: "Instance",
    inTheTerminal: "In the terminal",
    copyLogin: "Copy the login command",
    language: "Language",
    theme: "Theme",
    themeAutoShort: "Auto",
    themeLightShort: "Light",
    themeDarkShort: "Dark",
    themeAuto: "Theme: automatic",
    themeLight: "Theme: light",
    themeDark: "Theme: dark",
    themeShownLight: "Light theme",
    themeShownDark: "Dark theme",
    refresh: "Refresh",
    checkAgain: "Check again",
    expiredState: "Expired",
    expiredAgo: "{t} ago",
    expiredNow: "just now",
    modeLive: "Live",
    modeManual: "Manual",
    countUp: "going up",
    countDeleting: "deleting",
    readyGroup: "Ready · {n}",
    envAttentionGroup: "Attention · {n}",
    stateFailing: "Failing",
    statePressure: "Under pressure",
    stateUp: "Going up",
    stateReady: "Ready",
    create: "Create",
    liveMenu: "Updates",
    deletingState: "Deleting",
    wallOpen: "Wall",
    wallTitle: "Nereus · Environments",
    wallTabs: "The wall's views",
    wallLive: "Live",
    wallOverview: "Overview",
    wallHistory: "History",
    wallNow: "environments now",
    wallReady: "ready",
    wallFailing: "Workloads failing",
    wallAverage: "avg time to Ready · 24h",
    wallReadyOf: "Workloads ready",
    wallNoWorkloads: "No Workloads yet",
    wallNodes: "nodes",
    wallCpu: "CPU",
    wallMemory: "memory",
    wallTileFailing: "{n} failing",
    wallMore: "+ {n} more",
    wallLiveNone: "Nothing to show yet: no Environments.",
    wallChipUp: "Provisioning",
    wallLiveError: "The events did not load",
    wallKubernetes: "Kubernetes",
    wallExpires: "expires {t}",
    wallTagFailed: "FAILING",
    wallTagPressure: "PRESSURE",
    wallTagRecovered: "RECOVERED",
    wallTagReady: "READY",
    wallTagRequested: "NEW",
    wallTagDeleting: "DELETING",
    wallTagDeleted: "REMOVED",
    wallTagLast: "LAST",
    wallTagQuiet: "ALL QUIET",
    wallTagStep: "STEP",
    wallTagDeployment: "DEPLOYMENT",
    wallEvRequested: "requested by {by}",
    wallEvRequestedPlain: "requested",
    wallEvReady: "Ready in {t}",
    wallEvReadyPlain: "Ready",
    wallEvFailed: "failed · {reason}",
    wallEvPressure: "under pressure · {reason}",
    wallEvPressurePlain: "under pressure",
    wallEvRecovered: "back to Ready",
    wallEvFailedPlain: "failed",
    wallEvDeleting: "deleting after {t}",
    wallEvDeletingPlain: "deleting",
    wallEvDeleted: "removed",
    wallEvDeployment: "Deployment changed",
    wallEvStep: "step · {step}",
    wallHlUp: "Provisioning · {t} so far",
    wallHlUpPlain: "Provisioning",
    wallHlUpSmall: "its Nereid is creating it",
    wallHlReady: "Ready for {t}",
    wallHlReadyPlain: "Ready",
    wallHlReadySmall: "every Workload Ready",
    wallHlFailing: "{n} Workloads failing",
    wallHlFailed: "Failed",
    wallHlPressure: "Under pressure",
    wallHlReason: "{reason}",
    wallHlSince: "since {time}",
    wallHlDeleting: "Deleting",
    wallQuiet: "{n} environments Ready · nothing happened for {t}",
    wallPinMain: "Pin this shot: events go to the right column",
    wallUnpinMain: "Unpin this shot",
    wallPin: "Pin: never leaves the right column",
    wallUnpin: "Unpin",
    wallBring: "Bring to the main shot",
    wallEdge: "Width of the right column",
    wallRemoved: "Removed",
    wallRemovedSince: "Removed at {time} · the pin keeps it here",
    wallAgo: "{t} ago",
    wallFewer: "Fewer items in the right column",
    wallMoreItems: "More items in the right column",
    wallHistorySoon: "History is coming: the last two hours as lanes (#2743).",
    wallFull: "Full screen",
    wallFullExit: "Leave full screen",
    wallSettings: "Settings",
    wallClose: "Close",
    wallSheetCollapse: "Collapse settings",
    wallSheetExpand: "Expand settings",
    wallSheetClose: "Close settings",
    wallGroupColumn: "Live: the right column",
    wallGroupShows: "What the wall shows",
    wallGroupTabs: "Tabs",
    wallGroupShot: "Live: the main shot",
    wallSetItems: "Items",
    wallSetOrganization: "Organization",
    wallSetProject: "Project",
    wallSetUpdates: "Updates",
    wallAll: "All",
    wallUpdatesLive: "Live",
    wallUpdatesRefresh: "On refresh",
    wallSetRotateTabs: "Rotate between tabs",
    wallSetTabFor: "Each tab stays",
    wallSetHold: "A shot stays at least",
    wallSetTakes: "What takes the main shot",
    wallSetReset: "Reset",
    wallSetFollow: "Stay on an environment coming up until it is Ready",
    wallSetQuiet: "When nothing happens",
    wallQuietRotate: "Rotate",
    wallQuietOldest: "Oldest",
    wallSetQuietRotate: "Rotate every",
    wallMoveUp: "Move up",
    wallMoveDown: "Move down",
    wallKindFailed: "failing",
    wallKindPressure: "under pressure",
    wallKindReady: "Ready",
    wallKindDeleting: "deleting",
    wallKindDeleted: "removed",
    wallKindRequested: "new",
    wallKindStep: "steps",
    wallKindDeployment: "Deployments",
    wallKindRecovered: "recovered",
    wallPaused: "Paused · {n} changes",
    wallApply: "Apply",
    wallStateFailing: "Failing",
    wallStatePressure: "Under pressure",
    wallStateUp: "Going up",
    pendingOne: "1 change",
    pendingMany: "{n} changes",
    pendingNone: "Refresh",
    pendingApply: "Apply the changes",
    allGood: "All good",
    instanceReady: "Instance ready",
    attentionOne: "{n} needs attention",
    attentionMany: "{n} need attention",
    waitingOne: "{n} is waiting",
    waitingMany: "{n} are waiting",
    reefsOne: "{n} reef",
    reefsMany: "{n} reefs",
    nereidsOne: "{n} Nereid",
    nereidsMany: "{n} Nereids",
    othersOne: "{n} without a Nereid",
    othersMany: "{n} without a Nereid",
    onlyCore: "only the core · no reef",
    checked: "checked at {time}",
    checkedShort: "checked {time}",
    chipReady: "{n} ready",
    chipWaiting: "{n} waiting",
    chipAttention: "{n} need attention",
    attentionGroup: "Needs attention",
    attentionCount: "Needs attention · {n}",
    goodGroup: "All good · {n}",
    nereidsGroup: "Nereids · {n}",
    unservedGroup: "Reefs waiting for a Nereid · {n}",
    seeAll: "See all {n}",
    version: "Version",
    nereid: "Nereid",
    reason: "Reason",
    age: "Age",
    emptyTitle: "Install your first reef",
    emptyText: "Each reef adds an API, and a destination here if it has screens.",
    copy: "Copy the command",
    copied: "Copied",
    seeReefs: "See the available reefs",
    fromPortal: "Installing a reef from the portal comes later.",
    statusFailed: "The status did not load",
    filter: "Filter",
    filterAll: "All",
    // Environments' first chip (#3254): the live ones it counts, the expired apart under Expired.
    filterActive: "Live",
    filterAttention: "Attention",
    filterReady: "Ready",
    filterExpired: "Expired",
    filterEnvironments: "Filter environments",
    envNoneMatch: "No environments match.",
    expiredGroup: "Expired · {n}",
    envNothingTitle: "Pick an environment",
    envNothingLine: "Its details and its actions (edit, extend, delete) open here. A row's ⋮ reaches the same actions without opening it.",
    newerVersion: "Newer version",
    rowActions: "Actions for {name}",
    moreActions: "More actions",
    copyKubeconfig: "Copy kubeconfig",
    commandCopied: "Command copied",
    copyRefused: "Copy refused: {command}",
    editTitle: "Edit {name}",
    eventsTitle: "Events of {name}",
    envNoEvents: "No events in the last 2 hours.",
    envDeleted: "{name} deleted",
    envCreated: "{name} created",
    splitNothingLine: "Choose one from the list to see it here. Click it again, or the close button, to come back to this.",
    splitWiden: "Use the whole width",
    splitNarrow: "Show the list again",
    splitClose: "Close this item",
    splitList: "List",
    splitItem: "Item",
    factNereid: "Nereid",
    factKubernetes: "Kubernetes",
    factWorkloads: "Workloads",
    factSupported: "Supported until",
    details: "Details",
    detailOwner: "Owner",
    detailVersion: "Version",
    detailNewest: "Newest",
    servesTitle: "Serves · {n}",
    servesOne: "1 Project",
    servesMany: "{n} Projects",
    servesNone: "No Project",
    servesRoot: "root Project",
    servesAll: "Show all {n}",
    servesFewer: "Show fewer",
    servesRule: "Only the Projects it names: a sub-project is served only when it is named too.",
    servesOrganization: "Its Organization owns it and it names no Project, so no Workload may deploy here once the reach check is on.",
    servesNobody: "It has no owner and names no Project, so no Workload may deploy here once the reach check is on.",
    servesOther: "It names no Project, so no Workload may deploy here once the reach check is on.",
    // The list's Group by and Sort and the full Serves card (#3297).
    servesEdit: "Edit",
    servesGroup: "{root} · {n}",
    servesStopped: "Stop deploying here once saved: {list}.",
    deployYes: "Deploys",
    deployYesWhy: "its team may deploy here",
    deployNo: "Can't deploy",
    deployGone: "Removed",
    deployGoneWhy: "the right to deploy was removed by hand; not given again while it stays served",
    deployStuckOne: "1 Project served cannot deploy here yet:",
    deployStuckMany: "{n} Projects served cannot deploy here yet:",
    deployBind: "Bind again",
    deployNewTeam: "New team for {p}",
    deployBound: "Bound: {p}'s team may deploy into {env}",
    deployStill: "Nothing bound yet: {n} still cannot deploy into {env}",
    deployStillOne: "Nothing bound yet: 1 still cannot deploy into {env}",
    deployRule: "the Project's team may deploy here, and nothing else (the role environment-deployer, a binding on this Environment).",
    servesNeeded: "It served Projects: keep one at least, or delete it.",
    servesNoneYet: "None yet: choose at least one",
    servesNoneKept: "None: it may stay with none",
    factExpires: "Expires",
    factServes: "Serves",
    expiresNever: "Never",
    envViewChips: "Group by and sort",
    envGroupBy: "Group by",
    envGroupChip: "Group: {f}",
    envSortChip: "Sort: {f}",
    envSortLabel: "Sort: {f}, {d}",
    envSortColumn: "Sort by {f}, {d}",
    envGroupTitle: "{label} · {n}",
    groupNone: "None",
    groupProject: "Project",
    groupMandate: "Mandate",
    groupStatus: "Status",
    groupExpiry: "Expiry",
    sortName: "Name",
    sortServes: "Serves",
    sortExpires: "Expires",
    sortStatus: "Status",
    dirAsc: "Ascending",
    dirDesc: "Descending",
    dirAscWord: "ascending",
    dirDescWord: "descending",
    groupSeveral: "Several Projects",
    groupNoProject: "No Project",
    groupUnknown: "Unknown",
    bandWithin: "Within a day",
    bandDays: "A day or more",
    bandNever: "Never",
    factReef: "Reef",
    factP95: "p95",
    factEnvironment: "Environment",
    workload: "Workload",
    cpuRequest: "CPU request",
    memoryRequest: "Memory request",
    detailRecommended: "Recommended",
    none: "none",
    statusNothingTitle: "No Nereid chosen",
    filterNereids: "Filter Nereids",
    jump: "Search or jump to",
    jumpHint: "Search or jump to…",
    jumpClose: "Close the search",
    jumpResults: "Results",
    jumpNone: "Nothing matches",
    jumpScreen: "Screen",
    jumpTab: "Tab in {screen}",
    jumpEnvironment: "Environment",
    jumpEnvironmentOf: "Environment in {owner}",
    jumpNereid: "Nereid in {reefs}",
    jumpSettingOf: "Setting in {tab}",
    detailExpires: "Expires",
    inTime: "in {t}",
    ofQuotaShort: "of the quota",
    ofCapacityShort: "of capacity",
    wlWorkload: "Workload",
    wlRelease: "Release",
    wlState: "State",
    wlRequests: "Requests",
    wlLastHour: "Last hour",
    filterEmpty: "No reef here",
    view: "View",
    listView: "List view",
    gridView: "Grid view",
    searchOpen: "Search by name",
    searchNereids: "Search Nereids",
    searchClear: "Clear the text",
    searchClearShort: "Clear",
    searchClearAll: "Clear the search",
    searchCount: "{n} of {m} Nereids · “{q}”",
    searchNone: "No Nereid matches “{q}”.",
    searchNoneFiltered: "No Nereid matches “{q}” with this filter.",
    environments: "Environments",
    organizations: "Organizations",
    projects: "Projects",
    teams: "Teams",
    envFailed: "The Environments did not load",
    envEmptyTitle: "No environments yet",
    envEmptyText: "An environment is a Kubernetes cluster for a project, made by a Nereid such as k3d or vcluster. Create the first with the button at the bottom right, or apply a file that describes it.",
    workloadsEmpty: "Nothing delivered here yet: a Release with a Target in this Environment shows up here.",
    workloadsTitle: "Workloads · {n}",
    workloadIn: "Workload in {env}",
    healthHealthy: "Environment healthy",
    healthPressure: "Environment under pressure",
    healthNodes: "Nodes ready",
    healthPending: "Pods pending",
    healthCpu: "CPU requested",
    healthMemory: "Memory requested",
    ofQuota: "{v}% of the quota",
    ofCapacity: "{v}% of capacity",
    envPressure: "The environment {env} is under pressure: {reason}",
    noRoute: "no route at the edge",
    hintCpuLimit: "CPU of its limit",
    podsReady: "Pods ready",
    workloadsOne: "1 workload",
    workloadsMany: "{n} workloads",
    envAttentionOne: "1 needs attention",
    envAttentionMany: "{n} need attention",
    expiresIn: "expires in {t}",
    expiresWith: "Expires in {t}, with its workloads",
    upgradeAvailable: "↑ Kubernetes {latest} available",
    upgradeUntil: "↑ Kubernetes {latest} available · {version} supported until {until}",
    envMissing: "Environment {name} is not among the ones you see.",
    errorsShort: "{v} err",
    errors5xx: "{v} 5xx",
    noMetrics: "no metrics: install the metrics reef",
    back: "Back",
    range: "Range",
    signalRate: "Rate",
    signalErrors: "Errors",
    signalDuration: "Duration",
    signalSaturation: "Saturation",
    hintRate: "passes",
    hintErrors: "of passes",
    hintRequests: "requests",
    hintRequestErrors: "5xx of requests",
    hintDuration: "p95",
    hintSaturation: "busy",
    noData: "no data",
    pods: "Pods",
    cpu: "CPU",
    memory: "Memory",
    ofLimit: "{v} of {limit} limit",
    noLimit: "no limit",
    requestOf: "request {v}",
    noRequest: "no request",
    recommendedOf: "recommended {v}",
    noRecommendation: "no recommendation",
    recommendedSoon: "recommended after ~24 h of metrics",
    limitOf: "limit {v}",
    ready: "Ready",
    restarts24h: "Restarts · 24h",
    restartsOne: "{n} restart",
    restartsMany: "{n} restarts",
    noPods: "no pod in this range",
    reefsKinds: "Reefs and kinds",
    kindsOne: "{n} kind",
    kindsMany: "{n} kinds",
    noKinds: "no kind",
    kindsUnknown: "kinds not available",
    objects: "objects",
    "missing-queueDepth": "Queue depth",
    waitsOne: "waits for {issue}",
    waitsMany: "wait for {issue}",
    live: "Live",
    updated: "updated {time}",
    detailFailed: "The Nereid's numbers did not load",
    notInstalled: "this Nereid is not installed",
    "reef-presentations": "Presentations",
    drawerPlatform: "Platform",
    drawerWork: "Work",
    "tab-presentations-Sessions": "Sessions",
    "tab-webpush-Notifications": "Notifications",
    "tab-webpush-Devices": "Devices",
    pushTitle: "Notifications",
    pushSwitch: "Receive notifications",
    pushOff: "Off on this device",
    pushOn: "On for this device",
    pushWorking: "Working…",
    pushUnsupported: "This browser cannot receive notifications.",
    pushNotSetUp: "Notifications are not set up on this platform",
    pushInstallFirst: "On iPhone and iPad, add the portal to the Home Screen first (iOS 16.4 or later), then open it from there.",
    pushDenied: "Notifications are blocked. Allow them for this site in the browser's settings, then come back.",
    pushDefault: "The browser did not give permission: try again.",
    pushFailed: "The device could not be subscribed: try again.",
  },
  "pt-BR": {
    loading: "Carregando…",
    start: "Entre com a sua conta para continuar.",
    signin: "Entrar",
    groups: "Grupos",
    signout: "Sair",
    signedOut: "Você saiu",
    signinAgain: "Entrar de novo",
    signinEnded: "Seu login acabou",
    failed: "Algo deu errado",
    accountDisabled: "Sua conta está desativada",
    retry: "Tentar de novo",
    menu: "Menu",
    main: "Principal",
    status: "Status",
    account: "Conta",
    settings: "Configurações",
    profile: "Seu perfil",
    menuFold: "Recolher o menu",
    menuPin: "Fixar o menu aberto",
    close: "Fechar",
    access: "Acesso",
    role: "Papel",
    admin: "Administrador da plataforma",
    noGroup: "Nenhum grupo",
    session: "Sessão",
    signedInWith: "Entrou com",
    issuerOnly: "O login da instância",
    instance: "Instância",
    inTheTerminal: "No terminal",
    copyLogin: "Copiar o comando de login",
    language: "Idioma",
    theme: "Tema",
    themeAutoShort: "Auto",
    themeLightShort: "Claro",
    themeDarkShort: "Escuro",
    themeAuto: "Tema: automático",
    themeLight: "Tema: claro",
    themeDark: "Tema: escuro",
    themeShownLight: "Tema claro",
    themeShownDark: "Tema escuro",
    refresh: "Atualizar",
    checkAgain: "Verificar de novo",
    expiredState: "Expirado",
    expiredAgo: "há {t}",
    expiredNow: "agora há pouco",
    modeLive: "Ao vivo",
    modeManual: "Manual",
    countUp: "subindo",
    countDeleting: "apagando",
    readyGroup: "Prontos · {n}",
    envAttentionGroup: "Atenção · {n}",
    stateFailing: "Falhando",
    statePressure: "Sob pressão",
    stateUp: "Subindo",
    stateReady: "Pronto",
    create: "Criar",
    liveMenu: "Atualizações",
    deletingState: "Apagando",
    wallOpen: "Parede",
    wallTitle: "Nereus · Environments",
    wallTabs: "As vistas da parede",
    wallLive: "Ao vivo",
    wallOverview: "Visão geral",
    wallHistory: "Histórico",
    wallNow: "environments agora",
    wallReady: "prontos",
    wallFailing: "Workloads falhando",
    wallAverage: "média até Ready · 24h",
    wallReadyOf: "Workloads prontos",
    wallNoWorkloads: "Nenhum Workload ainda",
    wallNodes: "nós",
    wallCpu: "CPU",
    wallMemory: "memória",
    wallTileFailing: "{n} falhando",
    wallMore: "+ {n} outros",
    wallLiveNone: "Nada para mostrar ainda: não há Environments.",
    wallChipUp: "Provisionando",
    wallLiveError: "Os eventos não carregaram",
    wallKubernetes: "Kubernetes",
    wallExpires: "expira em {t}",
    wallTagFailed: "FALHA",
    wallTagPressure: "PRESSÃO",
    wallTagRecovered: "RECUPERADO",
    wallTagReady: "READY",
    wallTagRequested: "NOVO",
    wallTagDeleting: "APAGANDO",
    wallTagDeleted: "REMOVIDO",
    wallTagLast: "ÚLTIMO",
    wallTagQuiet: "TUDO CALMO",
    wallTagStep: "ETAPA",
    wallTagDeployment: "DEPLOYMENT",
    wallEvRequested: "pedido por {by}",
    wallEvRequestedPlain: "pedido",
    wallEvReady: "Ready em {t}",
    wallEvReadyPlain: "Ready",
    wallEvFailed: "falhou · {reason}",
    wallEvPressure: "sob pressão · {reason}",
    wallEvPressurePlain: "sob pressão",
    wallEvRecovered: "de volta a Ready",
    wallEvFailedPlain: "falhou",
    wallEvDeleting: "apagando após {t}",
    wallEvDeletingPlain: "apagando",
    wallEvDeleted: "removido",
    wallEvDeployment: "Deployment mudou",
    wallEvStep: "etapa · {step}",
    wallHlUp: "Provisionando · {t} até agora",
    wallHlUpPlain: "Provisionando",
    wallHlUpSmall: "o Nereid está criando",
    wallHlReady: "Ready há {t}",
    wallHlReadyPlain: "Ready",
    wallHlReadySmall: "todos os Workloads Ready",
    wallHlFailing: "{n} Workloads falhando",
    wallHlFailed: "Falhou",
    wallHlPressure: "Sob pressão",
    wallHlReason: "{reason}",
    wallHlSince: "desde {time}",
    wallHlDeleting: "Apagando",
    wallQuiet: "{n} environments Ready · nada aconteceu há {t}",
    wallPinMain: "Fixar este shot: os eventos vão para a coluna da direita",
    wallUnpinMain: "Soltar este shot",
    wallPin: "Fixar: nunca sai da coluna da direita",
    wallUnpin: "Soltar",
    wallBring: "Trazer para o shot principal",
    wallEdge: "Largura da coluna da direita",
    wallRemoved: "Removido",
    wallRemovedSince: "Removido às {time} · o pin o mantém aqui",
    wallAgo: "há {t}",
    wallFewer: "Menos itens na coluna da direita",
    wallMoreItems: "Mais itens na coluna da direita",
    wallHistorySoon: "O Histórico vem aí: as últimas duas horas em faixas (#2743).",
    wallFull: "Tela cheia",
    wallFullExit: "Sair da tela cheia",
    wallSettings: "Configurações",
    wallClose: "Fechar",
    wallSheetCollapse: "Recolher as configurações",
    wallSheetExpand: "Abrir as configurações",
    wallSheetClose: "Fechar as configurações",
    wallGroupColumn: "Live: a coluna da direita",
    wallGroupShows: "O que a parede mostra",
    wallGroupTabs: "Abas",
    wallGroupShot: "Live: o plano principal",
    wallSetItems: "Itens",
    wallSetOrganization: "Organização",
    wallSetProject: "Projeto",
    wallSetUpdates: "Atualizações",
    wallAll: "Todos",
    wallUpdatesLive: "Ao vivo",
    wallUpdatesRefresh: "Ao atualizar",
    wallSetRotateTabs: "Alternar entre as abas",
    wallSetTabFor: "Cada aba fica",
    wallSetHold: "Um plano fica no mínimo",
    wallSetTakes: "O que toma o plano principal",
    wallSetReset: "Restaurar",
    wallSetFollow: "Ficar num environment que sobe até ele ficar Ready",
    wallSetQuiet: "Quando nada acontece",
    wallQuietRotate: "Alternar",
    wallQuietOldest: "O mais antigo",
    wallSetQuietRotate: "Alternar a cada",
    wallMoveUp: "Subir",
    wallMoveDown: "Descer",
    wallKindFailed: "falhando",
    wallKindPressure: "sob pressão",
    wallKindReady: "Ready",
    wallKindDeleting: "apagando",
    wallKindDeleted: "removido",
    wallKindRequested: "novo",
    wallKindStep: "etapas",
    wallKindDeployment: "Deployments",
    wallKindRecovered: "recuperado",
    wallPaused: "Pausada · {n} mudanças",
    wallApply: "Aplicar",
    wallStateFailing: "Falhando",
    wallStatePressure: "Sob pressão",
    wallStateUp: "Subindo",
    pendingOne: "1 alteração",
    pendingMany: "{n} alterações",
    pendingNone: "Atualizar",
    pendingApply: "Aplicar as alterações",
    allGood: "Tudo certo",
    instanceReady: "Instância pronta",
    attentionOne: "{n} precisa de atenção",
    attentionMany: "{n} precisam de atenção",
    waitingOne: "{n} está aguardando",
    waitingMany: "{n} estão aguardando",
    reefsOne: "{n} reef",
    reefsMany: "{n} reefs",
    nereidsOne: "{n} Nereid",
    nereidsMany: "{n} Nereids",
    othersOne: "{n} sem Nereid",
    othersMany: "{n} sem Nereid",
    onlyCore: "só o core · nenhum reef",
    checked: "verificado às {time}",
    checkedShort: "verificado {time}",
    chipReady: "{n} prontos",
    chipWaiting: "{n} aguardando",
    chipAttention: "{n} precisam de atenção",
    attentionGroup: "Precisa de atenção",
    attentionCount: "Precisa de atenção · {n}",
    goodGroup: "Tudo certo · {n}",
    nereidsGroup: "Nereids · {n}",
    unservedGroup: "Reefs aguardando uma Nereid · {n}",
    seeAll: "Ver todos os {n}",
    version: "Versão",
    nereid: "Nereid",
    reason: "Motivo",
    age: "Idade",
    emptyTitle: "Instale seu primeiro reef",
    emptyText: "Cada reef adiciona uma API, e um destino aqui se tiver telas.",
    copy: "Copiar o comando",
    copied: "Copiado",
    seeReefs: "Ver os reefs disponíveis",
    fromPortal: "Instalar um reef pelo portal vem depois.",
    statusFailed: "O status não carregou",
    filter: "Filtro",
    filterAll: "Todos",
    filterActive: "Ativos",
    filterAttention: "Atenção",
    filterReady: "Prontos",
    filterExpired: "Expirados",
    filterEnvironments: "Filtrar ambientes",
    envNoneMatch: "Nenhum ambiente corresponde.",
    expiredGroup: "Expirados · {n}",
    envNothingTitle: "Escolha um ambiente",
    envNothingLine: "Os detalhes e as ações dele (editar, estender, apagar) abrem aqui. O ⋮ de uma linha chega às mesmas ações sem abri-la.",
    newerVersion: "Versão mais nova",
    rowActions: "Ações de {name}",
    moreActions: "Mais ações",
    copyKubeconfig: "Copiar kubeconfig",
    commandCopied: "Comando copiado",
    copyRefused: "A cópia foi recusada: {command}",
    editTitle: "Editar {name}",
    eventsTitle: "Eventos de {name}",
    envNoEvents: "Nenhum evento nas últimas 2 horas.",
    envDeleted: "{name} apagado",
    envCreated: "{name} criado",
    splitNothingLine: "Escolha um na lista para vê-lo aqui. Clique nele de novo, ou no botão de fechar, para voltar a isto.",
    splitWiden: "Usar a largura toda",
    splitNarrow: "Mostrar a lista de novo",
    splitClose: "Fechar este item",
    splitList: "Lista",
    splitItem: "Item",
    factNereid: "Nereid",
    factKubernetes: "Kubernetes",
    factWorkloads: "Workloads",
    factSupported: "Suporte até",
    details: "Detalhes",
    detailOwner: "Dono",
    detailVersion: "Versão",
    detailNewest: "Mais nova",
    servesTitle: "Atende · {n}",
    servesOne: "1 Project",
    servesMany: "{n} Projects",
    servesNone: "Nenhum Project",
    servesRoot: "Project raiz",
    servesAll: "Mostrar todos os {n}",
    servesFewer: "Mostrar menos",
    servesRule: "Só os Projects que ele nomeia: um subprojeto só é atendido quando também é nomeado.",
    servesOrganization: "A Organization é a dona e ele não nomeia nenhum Project: nenhum Workload poderá ser implantado aqui quando a checagem de alcance estiver ligada.",
    servesNobody: "Ele não tem dono e não nomeia nenhum Project: nenhum Workload poderá ser implantado aqui quando a checagem de alcance estiver ligada.",
    servesOther: "Ele não nomeia nenhum Project: nenhum Workload poderá ser implantado aqui quando a checagem de alcance estiver ligada.",
    // O Agrupar e o Ordenar da lista e o cartão Atende completo (#3297).
    servesEdit: "Editar",
    servesGroup: "{root} · {n}",
    servesStopped: "Deixam de implantar aqui ao salvar: {list}.",
    deployYes: "Implanta",
    deployYesWhy: "o time dele pode implantar aqui",
    deployNo: "Não implanta",
    deployGone: "Removido",
    deployGoneWhy: "o direito de implantar foi removido à mão; não é dado de novo enquanto ele continuar atendido",
    deployStuckOne: "1 Project atendido ainda não pode implantar aqui:",
    deployStuckMany: "{n} Projects atendidos ainda não podem implantar aqui:",
    deployBind: "Vincular de novo",
    deployNewTeam: "Novo time para {p}",
    deployBound: "Vinculado: o time de {p} pode implantar em {env}",
    deployStill: "Nada vinculado ainda: {n} ainda não podem implantar em {env}",
    deployStillOne: "Nada vinculado ainda: 1 ainda não pode implantar em {env}",
    deployRule: "o time do Project pode implantar aqui, e nada mais (o papel environment-deployer, um vínculo neste Environment).",
    servesNeeded: "Ele atendia Projects: mantenha pelo menos um, ou apague-o.",
    servesNoneYet: "Nenhum ainda: escolha pelo menos um",
    servesNoneKept: "Nenhum: pode continuar sem nenhum",
    factExpires: "Expira",
    factServes: "Atende",
    expiresNever: "Nunca",
    envViewChips: "Agrupar e ordenar",
    envGroupBy: "Agrupar",
    envGroupChip: "Grupo: {f}",
    envSortChip: "Ordem: {f}",
    envSortLabel: "Ordem: {f}, {d}",
    envSortColumn: "Ordenar por {f}, {d}",
    envGroupTitle: "{label} · {n}",
    groupNone: "Nenhum",
    groupProject: "Project",
    groupMandate: "Mandate",
    groupStatus: "Estado",
    groupExpiry: "Expiração",
    sortName: "Nome",
    sortServes: "Atende",
    sortExpires: "Expira",
    sortStatus: "Estado",
    dirAsc: "Crescente",
    dirDesc: "Decrescente",
    dirAscWord: "crescente",
    dirDescWord: "decrescente",
    groupSeveral: "Vários Projects",
    groupNoProject: "Nenhum Project",
    groupUnknown: "Desconhecido",
    bandWithin: "Em até um dia",
    bandDays: "Um dia ou mais",
    bandNever: "Nunca",
    factReef: "Reef",
    factP95: "p95",
    factEnvironment: "Ambiente",
    workload: "Workload",
    cpuRequest: "Request de CPU",
    memoryRequest: "Request de memória",
    detailRecommended: "Recomendado",
    none: "nenhum",
    statusNothingTitle: "Nenhuma Nereid escolhida",
    filterNereids: "Filtrar Nereids",
    jump: "Buscar ou ir para",
    jumpHint: "Buscar ou ir para…",
    jumpClose: "Fechar a busca",
    jumpResults: "Resultados",
    jumpNone: "Nada encontrado",
    jumpScreen: "Tela",
    jumpTab: "Aba em {screen}",
    jumpEnvironment: "Ambiente",
    jumpEnvironmentOf: "Ambiente em {owner}",
    jumpNereid: "Nereid em {reefs}",
    jumpSettingOf: "Configuração em {tab}",
    detailExpires: "Expira",
    inTime: "em {t}",
    ofQuotaShort: "da quota",
    ofCapacityShort: "da capacidade",
    wlWorkload: "Workload",
    wlRelease: "Release",
    wlState: "Estado",
    wlRequests: "Requisições",
    wlLastHour: "Última hora",
    filterEmpty: "Nenhum reef aqui",
    view: "Visualização",
    listView: "Lista",
    gridView: "Grade",
    searchOpen: "Buscar por nome",
    searchNereids: "Buscar Nereids",
    searchClear: "Limpar o texto",
    searchClearShort: "Limpar",
    searchClearAll: "Limpar a busca",
    searchCount: "{n} de {m} Nereids · “{q}”",
    searchNone: "Nenhuma Nereid corresponde a “{q}”.",
    searchNoneFiltered: "Nenhuma Nereid corresponde a “{q}” com este filtro.",
    environments: "Ambientes",
    organizations: "Organizações",
    projects: "Projetos",
    teams: "Times",
    envFailed: "Os ambientes não carregaram",
    envEmptyTitle: "Nenhum ambiente ainda",
    envEmptyText: "Um ambiente é um cluster Kubernetes de um projeto, feito por uma Nereida como k3d ou vcluster. Crie o primeiro com o botão no canto de baixo à direita, ou aplique um arquivo que o descreva.",
    workloadsEmpty: "Nada entregue aqui ainda: um Release com um Target neste ambiente aparece aqui.",
    workloadsTitle: "Workloads · {n}",
    workloadIn: "Workload em {env}",
    healthHealthy: "Ambiente saudável",
    healthPressure: "Ambiente sob pressão",
    healthNodes: "Nodes prontos",
    healthPending: "Pods pendentes",
    healthCpu: "CPU requisitada",
    healthMemory: "Memória requisitada",
    ofQuota: "{v}% da quota",
    ofCapacity: "{v}% da capacidade",
    envPressure: "O ambiente {env} está sob pressão: {reason}",
    noRoute: "sem rota no edge",
    hintCpuLimit: "CPU do seu limite",
    podsReady: "Pods prontos",
    workloadsOne: "1 workload",
    workloadsMany: "{n} workloads",
    envAttentionOne: "1 precisa de atenção",
    envAttentionMany: "{n} precisam de atenção",
    expiresIn: "expira em {t}",
    expiresWith: "Expira em {t}, com seus workloads",
    upgradeAvailable: "↑ Kubernetes {latest} disponível",
    upgradeUntil: "↑ Kubernetes {latest} disponível · {version} com suporte até {until}",
    envMissing: "O ambiente {name} não está entre os que você vê.",
    errorsShort: "{v} erro",
    errors5xx: "{v} 5xx",
    noMetrics: "sem métricas: instale o reef de métricas",
    back: "Voltar",
    range: "Intervalo",
    signalRate: "Taxa",
    signalErrors: "Erros",
    signalDuration: "Duração",
    signalSaturation: "Saturação",
    hintRate: "passagens",
    hintErrors: "das passagens",
    hintRequests: "requisições",
    hintRequestErrors: "5xx das requisições",
    hintDuration: "p95",
    hintSaturation: "ocupada",
    noData: "sem dados",
    pods: "Pods",
    cpu: "CPU",
    memory: "Memória",
    ofLimit: "{v} de {limit} de limite",
    noLimit: "sem limite",
    requestOf: "request {v}",
    noRequest: "sem request",
    recommendedOf: "recomendado {v}",
    noRecommendation: "sem recomendação",
    recommendedSoon: "recomendado após ~24 h de métricas",
    limitOf: "limite {v}",
    ready: "Prontos",
    restarts24h: "Reinícios · 24h",
    restartsOne: "{n} reinício",
    restartsMany: "{n} reinícios",
    noPods: "nenhum pod neste intervalo",
    reefsKinds: "Reefs e kinds",
    kindsOne: "{n} kind",
    kindsMany: "{n} kinds",
    noKinds: "nenhum kind",
    kindsUnknown: "kinds indisponíveis",
    objects: "objetos",
    "missing-queueDepth": "Profundidade da fila",
    waitsOne: "aguarda a {issue}",
    waitsMany: "aguardam a {issue}",
    live: "Ao vivo",
    updated: "atualizado às {time}",
    detailFailed: "Os números da Nereid não carregaram",
    notInstalled: "esta Nereid não está instalada",
    "reef-presentations": "Apresentações",
    drawerPlatform: "Plataforma",
    drawerWork: "Trabalho",
    "tab-presentations-Sessions": "Sessões",
    "tab-webpush-Notifications": "Notificações",
    "tab-webpush-Devices": "Dispositivos",
    pushTitle: "Notificações",
    pushSwitch: "Receber notificações",
    pushOff: "Desligadas neste dispositivo",
    pushOn: "Ligadas neste dispositivo",
    pushWorking: "Trabalhando…",
    pushUnsupported: "Este navegador não recebe notificações.",
    pushNotSetUp: "As notificações não estão configuradas nesta plataforma",
    pushInstallFirst: "No iPhone e no iPad, adicione o portal à Tela de Início primeiro (iOS 16.4 ou mais novo) e abra-o por lá.",
    pushDenied: "As notificações estão bloqueadas. Permita-as para este site nas configurações do navegador e volte.",
    pushDefault: "O navegador não deu a permissão: tente de novo.",
    pushFailed: "Não foi possível inscrever o dispositivo: tente de novo.",
  },
};

// The browser's own fetch, captured before any reef's module is imported (ADR 0022): a module that replaces
// window.fetch cannot intercept the portal's own calls.
const portalFetch = window.fetch.bind(window);

// What a screen may ask to get back after signing in again (#1910), as JSON: a Session's name and step fit many times.
const MAX_RESUME = 1024;

const SIGNIN_ENDED = "SignInEnded";

// The API's refusal of what the session's api sent (#3255): a 401 there came after the token was renewed and the call
// asked again, or after a renew that failed, so the sign-in ended; the error carries the code SignInEnded, never the
// API's "invalid token". A UserDisabled refusal also shows the full-screen failure (#3333).
function refused(response, body, fallback) {
  if (response.status === 401) {
    const ended = new Error(say("signinEnded"));
    ended.code = SIGNIN_ENDED;
    return ended;
  }
  const failure = new Error((body.error && body.error.message) || fallback);
  failure.code = body.error && body.error.code;
  if (failure.code === "UserDisabled") {
    fail(failure);  // disabled after the portal opened (#3333): the same full screen as at /v1/me
  }
  return failure;
}

// A screen's error box (#3255): its title and button say what failed and Try again, or, when the sign-in ended, say so
// and sign in again. The box's data-text keys change with it, so a language switch keeps the right words.
function errorBox(box, ended) {
  for (const [element, key] of [[box.querySelector("h2"), "signinEnded"], [box.querySelector("button"), "signinAgain"]]) {
    element.dataset.failed ??= element.dataset.text || "";
    const wanted = ended ? key : element.dataset.failed;
    if (wanted) {
      element.dataset.text = wanted;
      element.textContent = say(wanted);
    } else {
      delete element.dataset.text;
    }
  }
  box.dataset.ended = String(ended);
}

// The click of an error box's button: sign in again when the sign-in ended, else load again.
function retried(box, session, load) {
  return () => (box.dataset.ended === "true" ? session.again() : load());
}

// The language: the one chosen in the PT | EN switch, kept in this browser (#789); with none, the browser's own.
const LANGUAGE_KEY = "nereus.language";

function chosenLanguage() {
  try {
    const kept = window.localStorage.getItem(LANGUAGE_KEY);
    if (kept && TEXTS[kept]) {
      return kept;
    }
  } catch (error) {
    // Storage blocked (a private window): the browser's languages decide.
  }
  return (navigator.languages || [navigator.language]).some((tag) => /^pt\b/i.test(tag || "")) ? "pt-BR" : "en";
}

let language = chosenLanguage();
// Settings' Clock and Live updates (#2951), kept by prefs.js: the options of every time of day the portal writes (12 or 24
// hours, else the language's own), and whether a list reads again every 30 seconds while visible.
const prefs = window.nereusPrefs;
const hours = () => prefs.hours();
const liveUpdates = () => prefs.get("live") !== "off";
let texts = TEXTS[language];
// Redraws the texts built from data (who is signed in) after a switch; set once someone is signed in.
let redraw = () => {};
// The elements of the reefs' screens mounted so far: each gets lang again when the person switches the language.
const mounted = [];

// The navigation (#1846, #2944): nav.js keeps the mode ("drawer" or "bar", a phone's: the one the count of destinations
// chose on the last visit, #2943) and the menu's choice ("pinned" or "rail", the person's, from 1200 px) on <html> for the
// portal's CSS from before the first paint, and says where the menu is at the window's width (place()). Here, the count's
// choice, the button that pins or folds and, on every change, the `nav` attribute of each reef's screen, which a shadow
// root cannot read from the page: a screen with no bottom bar puts its FAB at the kit's 24 px (#2709).
const nav = window.nereusNav;

function setNav(mode) {
  nav.choose(mode);
}

// The button at the menu's top (#2944): it says what a press does, and whether the menu is open.
function drawPin() {
  const pin = document.getElementById("menu-pin");
  const pinned = nav.menu() === "pinned";
  pin.dataset.label = pinned ? "menuFold" : "menuPin";
  pin.setAttribute("aria-label", say(pin.dataset.label));
  pin.setAttribute("aria-expanded", String(pinned));
}

// The mode, the choice or the window's width changed where the menu is: the drawer closes and the groups follow.
function menuMoved() {
  // In place at once, never sliding (the bar that becomes the drawer slid away in sight): no transition until two frames drew it.
  const tabs = document.getElementById("tabs");
  tabs.setAttribute("data-moving", "");
  requestAnimationFrame(() => requestAnimationFrame(() => tabs.removeAttribute("data-moving")));
  drawer(false);
  arrangeDrawer();
}

document.addEventListener("nereus-nav", () => {
  for (const element of mounted) {
    element.setAttribute("nav", nav.mode());
  }
  drawPin();
  menuMoved();
});

for (const width of [nav.side, nav.pins]) {
  window.matchMedia(`(min-width: ${width}px)`).addEventListener("change", () => {
    menuMoved();
    // A phone turned wide while the Environments are on their way: the side menu does not wait for them.
    if (menuLaidOut) {
      menuReady();
    }
  });
}

// The menu shows only once its destinations and groups are laid out (#2943): app.css keeps it unseen, in its place, until then.
// The Environments' destination counts among them (environmentsKnown): on a phone, where the count picks the bar or the
// drawer, the menu waits for its first answer too, at most ENVIRONMENTS_WAIT_MS. From 600 px the menu's place never
// depends on the count, so it shows without waiting.
const ENVIRONMENTS_WAIT_MS = 3000;
let menuLaidOut = false;
function menuReady() {
  menuLaidOut = true;
  if (environmentsKnown || window.innerWidth >= nav.side) {
    document.getElementById("tabs").setAttribute("data-ready", "");
  }
}

// The theme (#2357): theme.js keeps the choice and sets it on <html>; here, the controls that show it (the corner's cycle,
// the account sheet's segmented button) and the theme shown, given to each reef's screen as its theme attribute.
const theme = window.nereusTheme;
const THEME_TEXTS = { auto: "themeAuto", light: "themeLight", dark: "themeDark" };
const GLYPHS = ["auto", "light", "dark"];
const themeOf = (id) => theme.themes.find((item) => item.id === id);
// A theme with no glyph of its own wears the glyph of its base; one with no words of its own is named by its name.
const glyphOf = (choice) => (GLYPHS.includes(choice) ? choice : (themeOf(choice) || theme.themes[0]).base);
const themeText = (choice) => (THEME_TEXTS[choice] ? say(THEME_TEXTS[choice]) : `${say("theme")}: ${(themeOf(choice) || {}).name}`);

function themed() {
  const choice = theme.choice();
  for (const option of document.querySelectorAll("[data-theme-choice]")) {
    option.setAttribute("aria-pressed", String(option.dataset.themeChoice === choice));
  }
  for (const cycle of document.querySelectorAll("[data-theme-cycle]")) {
    cycle.setAttribute("aria-label", themeText(choice));
    for (const glyph of cycle.querySelectorAll("[data-theme-glyph]")) {
      glyph.hidden = glyph.dataset.themeGlyph !== glyphOf(choice);
    }
  }
  // The status bar names the theme shown, as the pattern does (#2944): the choice is in Settings (#2951).
  const shown = theme.shown();
  document.getElementById("shell-theme").textContent = shown === "light" ? say("themeShownLight") : shown === "dark" ? say("themeShownDark") : themeOf(shown).name;
  // A reef's screen draws for a base scheme, light or dark, whatever the theme shown is called.
  for (const element of mounted) {
    element.setAttribute("theme", theme.base());
  }
}

function render() {
  for (const element of document.querySelectorAll("[data-text]")) {
    element.textContent = say(element.dataset.text);
  }
  for (const element of document.querySelectorAll("[data-label]")) {
    element.setAttribute("aria-label", say(element.dataset.label));
  }
  for (const element of document.querySelectorAll("[data-placeholder]")) {
    element.setAttribute("placeholder", say(element.dataset.placeholder));
  }
  for (const option of document.querySelectorAll("[data-language]")) {
    option.setAttribute("aria-pressed", String(option.dataset.language === language));
  }
  themed();
  document.getElementById("shell-language").textContent = LANGUAGE_NAMES[language];
  document.documentElement.lang = language;
  retitle();
  drawLive();
  for (const element of mounted) {
    element.lang = language;
  }
  redraw();
  if (settingsView) {
    settingsView.redraw();
  }
  if (acceptView) {
    acceptView.redraw(language);
  }
  if (onboardView) {
    onboardView.redraw(language);
  }
  if (orgView) {
    orgView.redraw();
  }
  if (context) {
    context.draw();
  }
}

function choose(next) {
  if (!TEXTS[next] || next === language) {
    return;
  }
  language = next;
  texts = TEXTS[language];
  try {
    window.localStorage.setItem(LANGUAGE_KEY, language);
  } catch (error) {
    // Not kept: the switch still holds for this page.
  }
  render();
}

function say(key, values = {}) {
  return texts[key].replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
}

// A text with a count: the key's One form for 1, its Many form otherwise (both languages need no more).
function counted(key, n) {
  return say(`${key}${n === 1 ? "One" : "Many"}`, { n });
}

function show(id) {
  for (const section of document.querySelectorAll("main > section")) {
    section.hidden = section.id !== id;
  }
  const away = !["status", "environments", "screen", "workload", "settings", "profile", "organizations", "projects", "teams"].includes(id);
  // The shell (#2944): the menu, the top bar and the status bar, on every screen of a destination.
  document.getElementById("tabs").hidden = away;
  document.getElementById("menu").hidden = away;
  document.getElementById("app-bar").hidden = away;
  document.getElementById("status-bar").hidden = away;
  drawLive();
}

// The status bar's left (#2944): Live and the time of the last update, as the screen shown declares it (#2948). The core's
// screens (the home, a Nereid's screen, the Environments) declare it with the event a reef's screen sends, nereus-heading
// with live: { on, updated }, from their own section; screens.js reads it the same way for both.
// By source (a core section's id), { on, updated }: live or not and when it was last read, null with nothing to say.
const liveOf = new Map();
const LANGUAGE_NAMES = { en: "English", "pt-BR": "Português" };
const CORE_SOURCES = ["status", "nereid", "environments"];

function shellLive(source, state) {
  const live = state && { on: state.on, updated: state.updated ? new Date(state.updated).toISOString() : null };
  document.getElementById(source).dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, detail: { live } }));
}

function followLive() {
  const loader = import("/screens.js");
  for (const source of CORE_SOURCES) {
    document.getElementById(source).addEventListener("nereus-heading", (event) => {
      if (event.target.id !== source) {
        return;
      }
      loader.then(({ declared }) => {
        liveOf.set(source, declared(null, event.detail).live);
        drawLive();
      }).catch(() => {});
    });
  }
}

function drawLive() {
  const shown = (id) => !document.getElementById(id).hidden;
  const source = shown("nereid") && (shown("status") || shown("workload")) && liveOf.get("nereid") ? "nereid" : ["environments", "status"].find(shown);
  const screen = shownScreen();
  const state = (source && liveOf.get(source)) || (screen && screen.live) || null;
  const live = document.getElementById("shell-live");
  live.hidden = !state;
  // On Environments the chip opens Live or Manual (#3153): a view setting, never an action of the top bar.
  const switches = source === "environments" && Boolean(state);
  live.disabled = !switches;
  if (switches) {
    live.setAttribute("aria-haspopup", "menu");
    live.setAttribute("aria-label", `${say("liveMenu")}: ${say(state.on ? "live" : "modeManual")}`);
  } else {
    live.removeAttribute("aria-haspopup");
    live.removeAttribute("aria-label");
  }
  document.getElementById("shell-live-text").textContent = state ? say(state.on ? "live" : "modeManual") : "";
  const updated = document.getElementById("shell-updated");
  updated.hidden = !state || !state.updated;
  updated.textContent = state && state.updated ? say("updated", { time: new Date(state.updated).toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit" }) }) : "";
}

// The top bar's path (#2944): the current destination's name, as its navigation label says it in this language, and the
// item chosen in it, when there is one.
// The Installation's alias (or name) from GET /v1/status, which the account sheet shows as the instance (#2024).
let instanceName = "";
// The last answer of GET /v1/status, and every screen GET /v1/screens answered: Settings' About reads them (#2951).
let statusAnswer = null;
let allScreens = [];
// Settings (#2951, settings.js), drawn once signed in: the shell asks it what it declares and calls it as a screen.
let settingsView = null;
// The invitation's accept screen (#2890), drawn again in the new language when the pill changes it.
let acceptView = null;
// The home with no Organization and its create-an-Organization flow (#2891), drawn again in the new language.
let onboardView = null;
// The Organization and Project screens (#2892, organizations.js): a destination once /v1/me lists an Organization.
let orgView = null;
// The Teams screen (#3293, teams.js): a destination beside the Organizations, once /v1/me lists an Organization.
let teamsView = null;
// The Projects screen (#3326, projects.js): a destination between the Organizations and the Teams, on the same condition.
let projectsView = null;
// The context in the bar (#3292, context.js): the breadcrumb of the current Organization (#2893) and the active Project,
// and its panel; shown once /v1/me lists an Organization of the person.
let context = null;
// A team's form (#3417, team-form.js): New team and Edit team, for the Teams, the Projects and the Serves card; null until
// the portal has started.
let teamForm = null;
// The Environments of the active Project (context.js's inProject); every one until the context is drawn.
let inActiveProject = (items) => items;
// Your profile (#2952, profile.js), in place of the account sheet: drawn once signed in, a screen to the shell as Settings is;
// the person and how they signed in, which it shows.
let profileView = null;
let personShown = { name: "", email: "", face: "", admin: false, groups: [] };
let viaShown = { via: null, host: "" };
// The Installation's address from GET /v1/status (#2045): its host and the nereus login line, null when it has none.
let instanceAddress = null;

// The instance: beside the mark and at the status bar's right; the profile's This session names it with the API's host and the
// line that signs the CLI in when it has an address (#2045, #2952).
function drawInstance() {
  // The instance beside the mark in the pinned menu and the drawer, and at the status bar's right (#2944).
  document.getElementById("drawer-instance").textContent = instanceName;
  const shell = document.getElementById("shell-instance");
  shell.textContent = instanceName;
  shell.hidden = !instanceName;
  if (profileView) {
    profileView.redraw();
  }
}

// A copy button next to a command: it copies the command's text and says so for two seconds.
function copies(button, command, icons) {
  button.append(icons.icon(document, "copy"));
  const label = button.dataset.label;
  button.addEventListener("click", () => {
    Promise.resolve(navigator.clipboard && navigator.clipboard.writeText(command.textContent)).then(() => {
      button.setAttribute("aria-label", say("copied"));
      button.dataset.copied = "true";
      setTimeout(() => {
        button.setAttribute("aria-label", say(label));
        delete button.dataset.copied;
      }, 2000);
    }).catch(() => {});
  });
}

// What reefs' screens declare (#2730, #2948): by screen id, { element, title, back, arrow, tabs, tab, action, live } from
// the screen's nereus-heading (screens.js declared).
const headings = new Map();

// What the reef's screen shown now declared, null when another screen shows or it declared nothing.
function shownScreen() {
  // Settings (#2951) declares its tabs; a Reef's screen in one of them declares the rest (its item's title, its live state).
  if (settingsView && !document.getElementById("settings").hidden) {
    const own = { element: settingsView, ...settingsView.declared() };
    const reef = settingsView.reef();
    const declared = reef && headings.get(reef.id);
    return declared ? { ...declared, tabs: own.tabs, tab: own.tab, tabElement: settingsView } : own;
  }
  // The profile (#2952) declares its tabs the same way; its Devices tab is the webpush Reef's screen.
  if (profileView && !document.getElementById("profile").hidden) {
    const own = { element: profileView, ...profileView.declared() };
    const reef = profileView.reef();
    const declared = reef && headings.get(reef.id);
    return declared ? { ...declared, tabs: own.tabs, tab: own.tab, tabElement: profileView } : own;
  }
  // The Organizations (#2892) declare their item and their actions (New Project, Invite) the same way.
  if (orgView && !document.getElementById("organizations").hidden) {
    return { element: orgView, ...orgView.declared() };
  }
  // The Projects (#3326) declare their tabs (an opened Project's with their counts), the opened Project and New environment.
  if (projectsView && !document.getElementById("projects").hidden) {
    return { element: projectsView, ...projectsView.declared() };
  }
  // The Teams (#3293) declare their tabs (an opened team's with their counts), the opened team and the FAB's Add.
  if (teamsView && !document.getElementById("teams").hidden) {
    return { element: teamsView, ...teamsView.declared() };
  }
  // The Environments (#3200), the portal's own screen, declare their actions as a Reef's screen does; the wall none.
  if (envActor && !document.getElementById("environments").hidden && document.getElementById("env-wall").hidden) {
    return { element: envActor, actions: envActor.actions, tabs: [] };
  }
  const section = document.getElementById("screen");
  const panel = section && !section.hidden ? section.querySelector(":scope > [data-panel]:not([hidden])") : null;
  return (panel && headings.get(panel.dataset.panel)) || null;
}

// The heading of the reef's screen shown now, when it asked for one with a title: an item it shows (a Session).
function shownHeading() {
  const found = shownScreen();
  return found && found.title ? found : null;
}

// A screen's own tabs (#2948), in the shell's tabs row: a button per tab the screen declared, its count beside the name,
// the selected one marked; a pick calls the screen's tab(id), and the screen says what is selected now. A reef with
// several screens keeps its screens as the row's tabs, and a screen's own are not drawn.
function drawOwnTabs(screen) {
  const row = document.getElementById("reef-tabs");
  const focused = document.activeElement && row.contains(document.activeElement) ? document.activeElement.dataset.own : null;
  for (const old of row.querySelectorAll("[data-own]")) {
    old.remove();
  }
  if ([...row.querySelectorAll("[data-screen]")].filter((tab) => !tab.hidden).length > 1) {
    return;
  }
  const tabs = screen ? screen.tabs : [];
  row.hidden = tabs.length === 0;
  for (const tab of tabs) {
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("role", "tab");
    button.dataset.own = tab.id;
    button.setAttribute("aria-selected", String(tab.id === screen.tab));
    button.textContent = tab.label;
    if (tab.count) {
      const count = document.createElement("span");
      count.className = "tab-count";
      count.textContent = String(tab.count);
      button.append(count);
    }
    const owner = screen.tabElement || screen.element;
    button.addEventListener("click", () => typeof owner.tab === "function" && owner.tab(tab.id));
    row.append(button);
    if (tab.id === focused) {
      button.focus();
    }
  }
  // The chosen tab shows whole in the row (#3520), on a tap and on a route that lands on a later tab; never the page.
  const selected = row.querySelector('[data-own][aria-selected="true"]');
  if (selected) {
    selected.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
}

// The modules the FAB draws with (icons.js, actions.js), set once the reefs' screens are wired.
let fabKit = null;
// The Environments' actions (#3200): what the screen offers the FAB and its act(id), once the screen is built.
let envActor = null;
// A screen's actions (#3509, the NDS's fab; ADR 0038 amended, #3153), at the bottom right: closed, always the round plus
// with no label. One action acts at the first tap, its name the plus's aria-label and tooltip; two to six are the speed
// dial, whose plus turns into a close and raises a labelled choice each; none, no FAB.
function drawFab(screen) {
  const zone = document.getElementById("shell-fab-zone");
  if (!fabKit) {
    zone.hidden = true;
    return;
  }
  const fab = fabKit.actions.fabOf(screen ? screen.actions : []);
  const button = document.getElementById("shell-fab");
  // Another screen: the + is no longer the one its write made busy (the write ends on its own, its token then stale).
  // The same screen keeps it busy whatever its actions become meanwhile (a can-i answer).
  if (fabWrite && (!screen || screen.element !== fabWrite.screen)) {
    fabWrite = null;
    busyFab(false);
  }
  const items = document.getElementById("shell-fab-items");
  const key = JSON.stringify(fab.entries);
  if (zone.dataset.key !== key) {
    zone.dataset.key = key;
    closeFab(false);
    // A choice is its label alone, no icon (#3509).
    items.replaceChildren(...fab.entries.map((entry) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "nk-fab-menu-item";
      item.setAttribute("role", "menuitem");
      item.dataset.id = entry.id;
      item.textContent = entry.label;
      return item;
    }));
  }
  zone.hidden = fab.kind === "none";
  // A FAB that comes back while a snackbar shows rises above it too (#3253).
  fabKit.actions.snackRoom(document);
  if (!button.querySelector("svg")) {
    button.prepend(fabKit.icons.icon(document, "add"));
  }
  zone.dataset.kind = fab.kind;
  labelFab();
  // Only a dial expands: one action or none has no aria-expanded at all.
  if (fab.kind === "dial") {
    button.setAttribute("aria-haspopup", "menu");
    button.setAttribute("aria-controls", "shell-fab-items");
    button.setAttribute("aria-expanded", String(zone.hasAttribute("data-open")));
  } else {
    button.removeAttribute("aria-haspopup");
    button.removeAttribute("aria-controls");
    button.removeAttribute("aria-expanded");
  }
}

// The write the + sent (#3509, NDS AF1): its screen and a token of its own, so only its own end gives the + back.
let fabWrite = null;

function busyFab(on) {
  const button = document.getElementById("shell-fab");
  button.disabled = on;
  if (on) {
    button.setAttribute("aria-busy", "true");
  } else {
    button.removeAttribute("aria-busy");
  }
}

// The plus's name, its aria-label and its tooltip: the one action's name; the dial's Create, or Close while it is open.
function labelFab() {
  const zone = document.getElementById("shell-fab-zone");
  const button = document.getElementById("shell-fab");
  const one = zone.dataset.kind === "one" && JSON.parse(zone.dataset.key || "[]")[0];
  const label = one ? one.label : say(zone.hasAttribute("data-open") ? "close" : "create");
  button.setAttribute("aria-label", label);
  button.title = label;
}

// Opens or closes the dial: the plus turns into a close and the choices rise, the first one focused.
function openFab() {
  document.getElementById("shell-fab-zone").toggleAttribute("data-open", true);
  document.getElementById("shell-fab").setAttribute("aria-expanded", "true");
  labelFab();
  const items = document.getElementById("shell-fab-items");
  items.hidden = false;
  const first = items.querySelector("[role=menuitem]");
  if (first) {
    first.focus();
  }
}

function closeFab(focus) {
  const zone = document.getElementById("shell-fab-zone");
  const button = document.getElementById("shell-fab");
  const open = zone.hasAttribute("data-open");
  zone.removeAttribute("data-open");
  if (button.hasAttribute("aria-expanded")) {
    button.setAttribute("aria-expanded", "false");
  }
  labelFab();
  document.getElementById("shell-fab-items").hidden = true;
  if (open && focus) {
    button.focus();
  }
}

// The FAB's presses: one action acts at once; the dial opens, and a pick closes it and calls the screen's act(id). The
// close, Escape, a tap outside (on the scrim, which keeps it from what is under) or leaving the dial with Tab closes it;
// the arrows move between its choices. An act(id) that returns its write's promise keeps the plus busy until it ends
// (NDS AF1, the busy look of the kit): disabled, aria-busy, a spinner in place of the plus; the shell holds it per screen.
function wireFab() {
  const zone = document.getElementById("shell-fab-zone");
  const button = document.getElementById("shell-fab");
  const items = document.getElementById("shell-fab-items");
  const act = (id) => {
    const found = shownScreen();
    if (found && typeof found.element.act === "function" && found.actions.some((each) => each.id === id)) {
      return found.element.act(id);
    }
    return undefined;
  };
  button.addEventListener("click", () => {
    const found = shownScreen();
    const entries = found ? found.actions : [];
    if (entries.length === 1) {
      // One write at a time: a second tap while it runs sends nothing.
      if (fabWrite) {
        return;
      }
      const sent = act(entries[0].id);
      if (sent && typeof sent.then === "function") {
        const token = {};
        fabWrite = { token, screen: found.element };
        busyFab(true);
        Promise.resolve(sent).catch((error) => console.error(error)).finally(() => {
          if (fabWrite && fabWrite.token === token) {
            fabWrite = null;
            busyFab(false);
          }
        });
      }
    } else if (zone.hasAttribute("data-open")) {
      closeFab(true);
    } else if (entries.length) {
      openFab();
    }
  });
  items.addEventListener("click", (event) => {
    const item = event.target.closest("[data-id]");
    if (item) {
      closeFab(true);
      act(item.dataset.id);
    }
  });
  zone.addEventListener("keydown", (event) => {
    if (!zone.hasAttribute("data-open")) {
      return;
    }
    const all = [...items.querySelectorAll("[role=menuitem]")];
    const at = all.indexOf(document.activeElement);
    // From the + the arrows step into the dial: up to the choice next to it (the last), down to the first.
    const from = document.activeElement === button ? { ArrowUp: all.length - 1, ArrowDown: 0, Home: 0, End: all.length - 1 }[event.key] : undefined;
    const to = at >= 0 ? { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: all.length - 1 }[event.key] : from;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      closeFab(true);
    } else if (to !== undefined && all.length) {
      event.preventDefault();
      all[(to + all.length) % all.length].focus();
    }
  });
  zone.addEventListener("focusout", (event) => {
    if (zone.hasAttribute("data-open") && event.relatedTarget && !zone.contains(event.relatedTarget)) {
      closeFab(false);
    }
  });
  // The scrim is the zone's own ::before: a tap on it reaches the zone itself.
  // A tap on the scrim gives the focus back to the +, as the × and Escape do.
  document.addEventListener("click", (event) => {
    if (zone.hasAttribute("data-open") && (event.target === zone || !zone.contains(event.target))) {
      closeFab(event.target === zone);
    }
  });
}

// The item one of the core's screens shows: the Environment opened, or the Nereid beside the home's list on a desktop.
function coreItem() {
  const shown = (id) => !document.getElementById(id).hidden;
  if (shown("environments") && shown("env-head")) {
    // The skeleton's item (#2946) has no name to show yet.
    return document.getElementById("env-split").hasAttribute("data-loading") ? "" : document.getElementById("env-name").textContent;
  }
  // The Nereid beside Status's list (#2947), or a Workload's numbers; the skeleton's (#2946) has no name to show yet.
  if ((shown("status") || shown("workload")) && shown("nereid")) {
    return document.getElementById("nereid").hasAttribute("aria-hidden") ? "" : document.getElementById("detail-name").textContent;
  }
  return "";
}

// A narrow Split of the core showing the route's item (#2945, #2947): the back arrow returns to its list; a Workload's
// numbers (#2305), to its Environment.
function coreBack() {
  const narrow = (section, id) => {
    const frame = document.getElementById(id);
    return !document.getElementById(section).hidden && frame.dataset.panes === "one" && frame.dataset.pane === "item";
  };
  return !shownHeading() && (narrow("environments", "env-split") || narrow("status", "status-split") || !document.getElementById("workload").hidden);
}

function retitle() {
  const current = document.querySelector('#tabs [aria-current="page"]');
  const label = current && current.querySelector(".label");
  // The Environments opened by their route (#2946) are named before their destination joins the menu.
  const screen = !document.getElementById("profile").hidden ? say("profile") : label ? label.textContent : document.getElementById("environments").hidden ? "" : say("environments");
  // A reef's screen showing one item (#2730): its title, and the back arrow in the menu button's place.
  const heading = shownHeading();
  const bar = document.getElementById("app-bar");
  const back = document.getElementById("app-back");
  // An item beside its list (#2948, back: false) has its title in the path and no arrow.
  const returns = heading ? heading.arrow : coreBack();
  bar.toggleAttribute("data-back", returns);
  back.hidden = !returns;
  back.setAttribute("aria-label", heading && heading.back ? heading.back : say("back"));
  // With an item, the title is the item's and the screen's name sits before it ("Environments / nereus"; under it on a phone).
  const item = heading ? heading.title : coreItem();
  document.getElementById("app-title").textContent = item || screen;
  const subtitle = document.getElementById("app-subtitle");
  // An opened item (a team, #3293) says what it is in its own line, "Team of payments", in place of the screen's name.
  subtitle.textContent = item ? (heading && heading.line) || screen : "";
  subtitle.hidden = !subtitle.textContent;
  drawOwnTabs(shownScreen());
  drawFab(shownScreen());
}

// The core's screens show and hide an item on their own: the path and the status bar follow what is on the screen.
function followCore() {
  const follow = new MutationObserver(() => {
    retitle();
    drawLive();
  });
  for (const id of ["status", "nereid", "environments", "env-head", "workload"]) {
    follow.observe(document.getElementById(id), { attributes: true, attributeFilter: ["hidden"] });
  }
  for (const id of ["env-split", "status-split"]) {
    follow.observe(document.getElementById(id), { attributes: true, attributeFilter: ["data-pane", "data-panes", "data-loading"] });
  }
  follow.observe(document.getElementById("nereid"), { attributes: true, attributeFilter: ["aria-hidden"] });
  for (const id of ["env-name", "detail-name"]) {
    follow.observe(document.getElementById(id), { childList: true, characterData: true, subtree: true });
  }
}

// The navigation (#1838): a destination (the home screen or a reef) and, inside a reef with several screens, the screen shown. Only
// that screen's panel shows; the destination is marked aria-current, the screen's primary tab aria-selected.
const lastScreen = new Map();

// The counts the reefs' screens report (#2666, badge.js): a small red number on the screen's destination and the total on the app's
// icon. One counter for the page, made on first use; the switch of the Devices screen turns it off (nereus-device).
let countsOf = null;
function counts() {
  countsOf ??= import("/badge.js").then((badge) => badge.counter({
    storage: window.localStorage,
    navigator,
    caches: window.caches,
    draw: (source, count) => {
      const indicator = document.querySelector(`#tabs [data-tab="${CSS.escape(source)}"] .indicator`);
      if (!indicator) {
        return;
      }
      let mark = indicator.querySelector(".count");
      if (!mark && count > 0) {
        mark = document.createElement("span");
        mark.className = "count";
        indicator.append(mark);
      }
      if (!mark) {
        return;
      }
      const text = count > 0 ? badge.label(count) : "";
      mark.hidden = count === 0;
      if (mark.textContent !== text) {
        mark.textContent = text;
        // It pops when it changes: the animation starts again.
        mark.classList.remove("pop");
        void mark.offsetWidth;
        mark.classList.add("pop");
      }
    },
    title: (total) => { document.title = total > 0 ? `(${total}) Nereus` : "Nereus"; },
  }));
  return countsOf;
}

function select(destination, screen = null) {
  clearSearches(destination);
  const settingsHash = destination !== "settings" && window.location.hash.startsWith("#/settings");
  const profileHash = destination !== "profile" && window.location.hash.startsWith("#/profile");
  const orgHash = destination !== "organizations" && window.location.hash.startsWith("#/organizations");
  const teamsHash = destination !== "teams" && window.location.hash.startsWith("#/teams");
  const projectsHash = destination !== "projects" && window.location.hash.startsWith("#/projects");
  if ((destination !== "environments" && window.location.hash.startsWith("#/environments")) || settingsHash || profileHash || orgHash || teamsHash || projectsHash || staleReefHash(window.location.hash, destination)) {
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
  }
  for (const button of document.querySelectorAll("#tabs [data-tab], #menu-settings, #menu-account")) {
    if ((button.dataset.tab || (button.id === "menu-account" ? "profile" : "settings")) === destination) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  }
  const row = document.getElementById("reef-tabs");
  let shown = 0;
  for (const tab of row.querySelectorAll("[data-screen]")) {
    const mine = tab.dataset.reef === destination;
    tab.hidden = !mine;
    shown += mine ? 1 : 0;
    tab.setAttribute("aria-selected", String(tab.dataset.screen === screen));
  }
  row.hidden = shown < 2;
  for (const panel of document.querySelectorAll("#screen > [data-panel]")) {
    screenShown(panel, panel.dataset.panel === screen);
  }
  if (screen) {
    lastScreen.set(destination, screen);
  }
  drawer(false);
  show(["status", "environments", "settings", "profile", "organizations", "projects", "teams"].includes(destination) ? destination : "screen");
  retitle();
}

// The modal navigation drawer, used when there are more than five destinations: the menu button opens it, a choice, the
// scrim or Escape closes it.
function drawer(open) {
  const tabs = document.getElementById("tabs");
  const scrim = document.getElementById("scrim");
  const menu = document.getElementById("menu");
  const place = nav.place();
  if (place !== "drawer" || !tabs.hasAttribute("data-ready")) {
    open = false;
  }
  const focusInside = tabs.hasAttribute("data-open") && tabs.contains(document.activeElement);
  tabs.toggleAttribute("data-open", open);
  // Closed, the drawer sits off screen: its destinations leave the keyboard's path and the screen reader's too (#3336).
  tabs.toggleAttribute("inert", place === "drawer" && !open);
  scrim.hidden = !open;
  menu.setAttribute("aria-expanded", String(open));
  // Closed with the focus inside, the focus goes back to the menu button, never to the page's start (#3336).
  if (!open && focusInside && !menu.hidden) {
    menu.focus();
  }
}

// The menu's groups (#2709, #2944): in the drawer and at the side (the rail, the pinned menu), the destinations sit in Platform, Work,
// You order, each group under a heading and a divider between groups (the CSS shows the heading, the divider or both); in a phone's
// bar the DOM keeps the order the destinations came in, with no heading. The headings and dividers are no destination: a new call
// takes the old ones away and lays everything out again for where the menu is now, between the menu's head and its foot.
async function arrangeDrawer() {
  const loader = await import("/screens.js");
  const tabs = document.getElementById("tabs");
  for (const old of tabs.querySelectorAll("[data-drawer]")) {
    old.remove();
  }
  const buttons = new Map([...tabs.querySelectorAll(":scope > button[data-tab]")].map((button) => [button.dataset.tab, button]));
  for (const item of loader.drawerLayout([...buttons.keys()], nav.place())) {
    if (item.type === "tab") {
      tabs.append(buttons.get(item.id));
      continue;
    }
    if (item.divider) {
      const divider = document.createElement("hr");
      divider.className = "drawer-divider";
      divider.dataset.drawer = "";
      tabs.append(divider);
    }
    const heading = document.createElement("h2");
    heading.className = "drawer-group";
    heading.dataset.drawer = "";
    const key = `drawer${item.group.charAt(0).toUpperCase()}${item.group.slice(1)}`;
    heading.dataset.text = key;
    heading.textContent = say(key);
    tabs.append(heading);
  }
  tabs.append(document.getElementById("menu-foot"));
}

// A destination's button: the icon in its active indicator, the label under it (or beside it, in the drawer).
function destinationButton(icons, id, iconName) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.tab = id;
  const indicator = document.createElement("span");
  indicator.className = "indicator";
  indicator.append(icons.icon(document, iconName));
  const label = document.createElement("span");
  label.className = "label";
  button.append(indicator, label);
  return { button, label };
}

// A destination per installed reef, its screens as primary tabs. A failure to read them leaves the portal as it was:
// no reef destination, the rest working. A screen's module is imported on its first open only.
// session.user() is the person's current user, renewed in the background (#1758); session.renew() gets a new one now.
// How many of the portal's own destinations show (Status, and Environments when the instance serves its reef, #2304),
// and the rule that turns the bar into a drawer, once the reefs' screens loaded.
let navigation = null;
// Whether the Environments' destination is decided (its first answer came, served or not). Until then the count of
// destinations is short by one when the instance serves them: a phone's menu keeps the mode of the last visit, never the
// bar a short count picks and the drawer the whole count picks a second later (the bar showed for the length of the
// Environments' first read, then gave way to the drawer).
let environmentsKnown = false;
// Shows or hides a screen's panel; screens.js replaces it to tell a screen shown again (nereus-screen-shown, #2728).
let screenShown = (panel, shown) => { panel.hidden = !shown; };
// The reefs' screens and the way to open one (#2222): set once /v1/screens is read, so a hash #/<reef>/<tab>/... opens its tab.
let reefItems = [];
// The Reefs' screens placed in Settings (#2951), and how one is mounted in the panel Settings gives it; those placed in the
// profile (#2952), mounted the same way.
let settingsTabs = [];
let profileTabs = [];
let mountSetting = () => {};
let openReefScreen = null;
let reefScreenOf = () => null;
let staleReefHash = () => false;
const fixedDestinations = () => document.querySelectorAll('#tabs [data-tab="status"], #tabs [data-tab="environments"], #tabs [data-tab="organizations"], #tabs [data-tab="projects"], #tabs [data-tab="teams"]').length;

// The top app bar's back arrow (#2730): the shown screen's own back(), which then gives the bar back with a null title.
// Wired before the first route, never after /v1/screens: the portal's own screens (the Organizations, #3259) show the
// arrow while that read is on its way or after it failed, and a tap then must still give the list back.
function wireBack(icons) {
  const appBack = document.getElementById("app-back");
  appBack.append(icons.icon(document, "back"));
  appBack.addEventListener("click", () => {
    const heading = shownHeading();
    if (heading && typeof heading.element.back === "function") {
      heading.element.back();
    }
  });
}

async function reefScreens(session, icons) {
  // screens.js captures the native fetch when it loads, before any reef module; the session's api (start()) holds the token getter.
  const loader = await import("/screens.js");
  const api = session.api;
  screenShown = loader.setShown;
  const response = await api.get("/v1/screens");
  if (!response.ok) {
    throw new Error(`/v1/screens: ${response.status}`);
  }
  const tabs = document.getElementById("tabs");
  const row = document.getElementById("reef-tabs");
  const screen = document.getElementById("screen");
  const opened = new Set();
  // The FAB (#3153): the shown screen's actions, each a call of its own act(id).
  fabKit = { icons, actions: await import("/actions.js") };
  wireFab();
  retitle();
  const open = (destination, item, resume) => {
    select(destination, item.id);
    mount(item, resume);
  };
  // A screen is mounted once, on its first open, or at start when it counts what waits for the person (#2666).
  const mount = (item, resume) => {
    if (opened.has(item.id)) {
      return;
    }
    opened.add(item.id);
    // A screen placed in Settings (#2951) or in the profile (#2952) has its panel there, made by settings.js or profile.js.
    const panel = item.panel || screen.querySelector(`[data-panel="${CSS.escape(item.id)}"]`);
    // A screen whose sign-in ended asks to sign in again (#1910) and gets back what it gave, reopened on its own.
    const signin = (wanted) => session.signin(item.id, wanted);
    const count = (reef, number) => counts().then((counter) => counter.report(reef, number));
    const heading = (element, detail) => {
      headings.set(item.id, { element, ...loader.declared(headings.get(item.id), detail) });
      retitle();
      drawLive();
    };
    const deps = { doc: document, importer: (url) => import(url), registry: customElements, api, lang: language, theme: theme.base(), nav: nav.mode(), signin, resume, count, heading };
    loader.open(item, panel, deps).then((element) => element && mounted.push(element));
  };
  allScreens = loader.screens(await response.json());
  const found = loader.destinations(allScreens);
  // The screens placed in Settings (#2951) are its tabs, mounted in their panel on their first open.
  settingsTabs = loader.settingsTabs(allScreens);
  mountSetting = (item, panel) => mount({ ...item, panel });
  if (settingsView) {
    settingsView.redraw();
  }
  profileTabs = loader.profileTabs(allScreens);
  if (profileView) {
    profileView.redraw();
  }
  // A row of an older API, with no icon of its own, shows its reef's screen's icon (#1773).
  for (const destination of found) {
    reefIcons.set(destination.reef, destination.icon);
  }
  redrawStatus();
  redrawDetail();
  navigation = loader.navigation;
  if (environmentsKnown) {
    setNav(navigation(found.length + fixedDestinations()));
  }
  for (const destination of found) {
    const { button, label } = destinationButton(icons, destination.id, destination.icon);
    const key = `reef-${destination.reef}`;
    if (destination.label) {
      label.textContent = destination.label;
    } else if (TEXTS.en[key]) {
      label.dataset.text = key;
      label.textContent = say(key);
    } else {
      label.textContent = destination.fallback;
    }
    button.addEventListener("click", () => {
      const last = lastScreen.get(destination.id);
      open(destination.id, destination.screens.find((item) => item.id === last) || destination.screens[0]);
    });
    tabs.append(button);
    for (const item of destination.screens) {
      const tab = document.createElement("button");
      tab.type = "button";
      tab.setAttribute("role", "tab");
      tab.dataset.reef = destination.id;
      tab.dataset.screen = item.id;
      tab.hidden = true;
      // A reef's tab is named by the reef; the portal translates the ones it knows (#1838), else shows it as given.
      const tabKey = `tab-${destination.reef}-${item.tab}`;
      if (TEXTS.en[tabKey]) {
        tab.dataset.text = tabKey;
        tab.textContent = say(tabKey);
      } else {
        tab.textContent = item.tab;
      }
      tab.addEventListener("click", () => open(destination.id, item));
      row.append(tab);
      const panel = document.createElement("div");
      panel.dataset.panel = item.id;
      panel.hidden = true;
      screen.append(panel);
    }
  }
  await arrangeDrawer();
  menuReady();
  reefItems = found.flatMap((destination) => destination.screens);
  openReefScreen = (item) => open(item.reef, item);
  reefScreenOf = (hash) => loader.screenRoute(hash, reefItems);
  staleReefHash = (hash, destination) => loader.staleHash(hash, destination, reefItems);
  // A link that arrived before the screens were read opens its tab now.
  if (loader.screenRoute(window.location.hash, reefItems)) {
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  }
  // Back from signing in again (#1910): the screen that asked opens at once, with what it asked to get back.
  const back = session.back;
  const asked = back && found.find((destination) => destination.screens.some((item) => item.id === back.screen));
  if (asked) {
    open(asked.id, asked.screens.find((item) => item.id === back.screen), back.resume);
  }
  // The screens that count start now, hidden (the ones opened above stay as they are), so the number shows before the person opens them.
  const { COUNTING } = await import("/badge.js");
  for (const item of reefItems.filter((each) => COUNTING.includes(each.id))) {
    mount(item);
  }
}

// The full-screen failure, with a retry and a Sign out (#3333). A disabled User (the API's UserDisabled) reads its own
// title over the API's line.
function fail(error) {
  const title = document.querySelector("#failed h1");
  title.dataset.text = error && error.code === "UserDisabled" ? "accountDisabled" : "failed";
  title.textContent = say(title.dataset.text);
  document.getElementById("reason").textContent = String((error && error.message) || error);
  show("failed");
}

async function settings() {
  const response = await portalFetch("/config.json", { cache: "no-store" });
  if (!response.ok) {
    throw new Error((await response.json().catch(() => ({}))).error || `config.json: ${response.status}`);
  }
  return response.json();
}

function manager(config) {
  // Tokens in memory only (spec 0008): reopening the app finds no user and tries a silent login (prompt=none, login.js,
  // #1256), which returns at once while Keycloak's session lasts. Only the login's state and PKCE verifier cross the
  // redirect, in sessionStorage.
  return new oidc.UserManager({
    authority: config.issuer,
    client_id: config.clientId,
    redirect_uri: `${config.publicUrl}/callback`,
    post_logout_redirect_uri: `${config.publicUrl}/signed-out`,
    response_type: "code",
    scope: "openid profile email",
    userStore: new oidc.WebStorageStateStore({ store: new oidc.InMemoryWebStorage() }),
    // The portal renews the access token itself (#1758, start()), so the timer and a 401 share one renew: with rotated
    // refresh tokens, two at once would spend the same one.
    automaticSilentRenew: false,
    monitorSession: false,
    loadUserInfo: false,
  });
}

async function me(user) {
  const response = await portalFetch("/v1/me", { headers: { Authorization: `Bearer ${user.access_token}` }, cache: "no-store" });
  if (!response.ok) {
    throw new Error(`/v1/me: ${response.status}`);
  }
  const found = await response.json();
  // A disabled User (#3333): /v1/me stays open and carries the refusal every other route answers, which fail() shows.
  if (found.refusal && found.refusal.code === "UserDisabled") {
    throw Object.assign(new Error(String(found.refusal.message)), { code: found.refusal.code });
  }
  return found;
}

// The account (#2024): the avatar in the top app bar and at the menu's foot, and the profile they open (#2952), filled from GET
// /v1/me. Drawn again on a language switch and when the instance's name arrives with the status.
function signedIn(config, person, account) {
  redraw = () => {
    signedIn(config, person, account);
    redrawStatus();
    redrawDetail();
    redrawPlaces();
    if (profileView) {
      profileView.redraw();
    }
  };
  const face = account.initials(person);
  const name = person.name || person.email || person.sub;
  const email = person.name && person.email ? person.email : "";
  document.getElementById("avatar-face").textContent = face;
  // The account at the menu's foot (#2944): the same face, with the name and the e-mail when the menu is pinned.
  document.getElementById("menu-avatar-face").textContent = face;
  document.getElementById("menu-name").textContent = name;
  document.getElementById("menu-email").textContent = email;
  personShown = { name, email, face, admin: account.role(person.groups) === "admin", groups: Array.isArray(person.groups) ? person.groups : [] };
  const via = account.signedInWith(person, config.issuer);
  viaShown = { via: via.provider, host: via.host };
  drawInstance();
}

// This device's notifications (#2149) for a reef's screen (#2218, push.js, subscribeEvent): the document listens for
// `nereus-subscribe` and answers detail.done with the result of the subscribe; `nereus-device` answers the state and the name of
// this device's Subscription (#2662), and signs the person out of this device when the profile's Devices tab asks (#2952).
function notificationsSwitch(session, config, loader, push) {
  const api = session.api;
  const device = push.notifications({
    navigator,
    Notification: window.Notification,
    config,
    api,
    storage: window.localStorage,
    person: (session.user()?.profile || {}).sub || null,
    standalone: window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true,
  });
  let shown = "off";
  const refresh = async () => {
    shown = await device.state();
  };
  // A subscribe already in progress answers a second ask with the same Promise, never a second permission prompt.
  let pending = null;
  document.addEventListener("nereus-subscribe", (event) => {
    if (pending) {
      if (event.detail && typeof event.detail === "object") {
        event.detail.done = pending;
      }
      return;
    }
    push.subscribeEvent(event, async () => {
      const result = await device.subscribe();
      await refresh();
      return result;
    });
    pending = (event.detail && event.detail.done) || null;
    if (pending) {
      pending.then(() => { pending = null; });
    }
  });
  // This device, for a reef's screen (#2662, push.js deviceEvent): the switch's state and the Subscription's name, after turning
  // the notifications off when the screen asks for it.
  document.addEventListener("nereus-device", (event) => {
    push.deviceEvent(event, async (action) => {
      if (action === "sign-out") {
        await signOut();
        return null;
      }
      if (action === "unsubscribe") {
        await device.unsubscribe();
      }
      // "Count on Approvals" (#2666): the switch of the Devices screen, kept in this browser.
      const counter = await counts();
      if (action === "count-on" || action === "count-off") {
        await counter.setEnabled(action === "count-on");
      }
      await refresh();
      return { state: shown, name: device.name(), count: counter.enabled() };
    });
  });
  pushLeave = () => device.leave();
  refresh().catch(() => { shown = "unsupported"; });
}

// The home screen (#740): GET /v1/status as a summary card and the rows, problems first. Drawn again after every load,
// a language switch, and when the reefs' icons arrive; reloaded every 30 seconds while it is visible, never in the
// background, on the refresh button and on a pull from the top. Each Nereid's signals (#744): filter chips over the
// rows, a list (the RED line and a sparkline per row) or a grid of cards, the view kept in this browser.
const reefIcons = new Map();
let redrawStatus = () => {};
// The Environments' redraw, for a change of language.
let redrawPlaces = () => {};
// Signs the person out of this device: the portal's Sign out, which the profile's Devices tab asks for too (#2952).
let signOut = async () => {};
// Deletes this person's Subscription and unsubscribes the device before they sign out (#2149), best effort.
let pushLeave = async () => {};
// What empties and closes each destination's searches (#2303, #2304): switching to another destination calls them, so
// the text lives only in its own screen.
const searchClears = new Map();

function clearSearches(except = null) {
  for (const [destination, clears] of searchClears) {
    if (destination !== except) {
      clears.forEach((clear) => clear());
    }
  }
}

// The home's last rows, which give a Nereid's numbers (#2176) its state, reason and version; and their redraw.
let statusItems = [];
let redrawDetail = () => {};
// The Nereid the item's pane shows ({reef, nereid}, null with none), which the list marks; markSelected marks it,
// statusLoaded tells the routing the home's rows arrived, statusSkeleton draws the item's pane on the skeleton (#2946).
let selected = null;
let markSelected = () => {};
let statusLoaded = () => {};
let statusSkeleton = () => {};
// The frame's panes changed (one or two): the routing picks again, while Status shows.
let statusLayout = () => {};

// A name with the search's match underlined (#2303): a <mark> around the part that holds the text, else the plain name.
function named(tag, className, name, parts) {
  const node = element(tag, className);
  if (parts) {
    node.append(parts[0], element("mark", "", parts[1]), parts[2]);
  } else {
    node.textContent = name;
  }
  return node;
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

const SVG_NS = "http://www.w3.org/2000/svg";

// The sparkline of a row's rate in the last hour (status.js, sparkline), coloured by its state through CSS; null when
// the series has under two points.
function sparkline(home, series) {
  const found = home.sparkline(series, 100, 28);
  if (!found) {
    return null;
  }
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", "nk-spark");
  svg.setAttribute("viewBox", "0 0 100 28");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  for (const [className, d] of [["nk-spark-area", found.area], ["nk-spark-line", found.line]]) {
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("class", className);
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}

// A state's tone in the kit (.nk-item-state): Ready is ok, any other state warns, waiting is neutral.
const LEVEL_TONES = { ready: "ok", attention: "warn", waiting: "neutral" };

// The home screen (#740), Status on the kit's Split frame (#2947): at the left the Nereids (GET /v1/status, one row per
// Nereid, then the reefs waiting for one) under a one-line summary, a filter by name and the chips, problems first; at
// the right the Nereid chosen, its numbers (nereidScreen). Side by side the list opens with the first Nereid needing
// attention chosen, which the URL does not name; a click on the chosen row or on close leaves nothing chosen, and the
// item's pane says so with the list's numbers. A narrow frame shows one pane, and the shell's back arrow returns to the
// list. Asked again every 30 s while visible; before the first answer the Split is drawn on the skeleton (#2946).
function homeScreen(session, icons, home, config, account, split) {
  const view = { answer: null, error: null, checked: null, loading: false, filter: "all", search: "", closed: false };
  const rowsRoot = document.getElementById("status-rows");
  const splitRoot = document.getElementById("status-split");
  // Nothing chosen: the route becomes the home's, and the item's pane says so.
  const leave = () => {
    view.closed = true;
    if (home.route(window.location.hash)) {
      window.history.pushState(null, "", window.location.pathname + window.location.search);
    }
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  };
  const frame = split.splitFrame(splitRoot, {
    words: () => ({ widen: say("splitWiden"), narrow: say("splitNarrow") }),
    onClose: leave,
    onLayout: () => statusLayout(),
  });

  // A name with the search's match underlined (#2303).
  const underlined = (tag, className, name) => named(tag, className, name, home.marked(name, view.search));

  // A row of the list (#2947): an icon tile, the Nereid, its state at the end and one line (its reefs, the reason when it
  // needs attention, its RED numbers). A row with a Nereid opens it; a reef waiting for one opens nothing.
  const row = (item) => {
    const link = element(home.hasNereid(item) ? "a" : "div", "nk-pane-row");
    if (home.hasNereid(item)) {
      link.href = home.routeHash({ reef: item.reef, nereid: item.nereid, range: home.DEFAULT_RANGE });
    }
    const itemLevel = home.level(item.status);
    link.dataset.level = itemLevel;
    const tile = element("span", "nk-pane-row-tile");
    tile.append(icons.icon(document, home.icon(item, reefIcons)));
    const waits = home.unserved([item]).length > 0;
    const state = element("span", "nk-item-state", item.status || "Unknown");
    state.dataset.tone = LEVEL_TONES[itemLevel];
    // One line, cut when it does not fit: the whole of it on hover.
    const meta = element("span", "nk-pane-row-meta", home.rowMeta(item, language, (v) => say("errorsShort", { v })));
    meta.title = meta.textContent;
    link.append(tile, underlined("span", "nk-pane-row-name", waits ? item.reef : home.face(item).title), state, meta);
    return link;
  };

  // A tile of the item's pane with nothing chosen: a label over a number.
  const tile = (label, value) => {
    const box = element("div", "nk-tile");
    box.append(element("span", "nk-tile-label", label), element("b", "nk-tile-value", value));
    return box;
  };

  // The rows the list draws: placeholder on the skeleton's answer (#2946), with nothing shown as chosen.
  const drawList = (answer, placeholder = false) => {
    const found = home.summary(answer);
    const installation = answer && answer.installation;
    if (!placeholder) {
      instanceName = (installation && (installation.alias || installation.name)) || "";
      instanceAddress = account.instance(installation);
      statusAnswer = answer;
      drawInstance();
      retitle();
    }
    // The summary, one line: the worst state, how many are ready and when the list was read.
    const summary = document.getElementById("summary");
    summary.dataset.level = view.error ? "attention" : found.level;
    summary.setAttribute("aria-busy", String(view.loading));
    document.getElementById("refresh").setAttribute("aria-busy", String(view.loading));
    document.getElementById("summary-dot").dataset.tone = view.error ? "error" : { ready: "ok", waiting: "neutral", attention: "warn" }[found.level];
    let title = say("allGood");
    if (view.error) {
      title = say("statusFailed");
    } else if (found.attention) {
      title = counted("attention", found.attention);
    } else if (found.waiting) {
      title = counted("waiting", found.waiting);
    } else if (found.empty) {
      title = say("instanceReady");
    }
    document.getElementById("summary-title").textContent = (answer && !placeholder) || view.error ? title : say("loading");
    const line = document.getElementById("summary-line");
    // The skeleton's line (#2946) is a bar with no words: a space holds its place.
    line.textContent = placeholder ? " " : [
      answer && !found.empty && found.ready && !view.error ? say("chipReady", { n: found.ready }) : "",
      view.checked ? say("checkedShort", { time: view.checked.toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit" }) }) : "",
    ].filter(Boolean).join(" · ");
    // One line, cut when it does not fit: the whole of it, with the reefs and Nereids counted, on hover.
    line.title = placeholder || !answer ? "" : [line.textContent, found.empty ? say("onlyCore") : [counted("reefs", found.reefs), counted("nereids", found.nereids)].join(" · ")].filter(Boolean).join(" · ");
    // The home reads the status again every 30 seconds while it shows: Live, in the status bar (#2944).
    // A read that failed after one that worked keeps the time of the last answer (#3255).
    shellLive("status", view.checked && !placeholder ? { on: liveUpdates(), updated: view.checked } : null);

    document.getElementById("status-error").hidden = !view.error;
    errorBox(document.getElementById("status-error"), Boolean(view.error) && view.ended);
    document.getElementById("status-reason").textContent = view.ended ? "" : view.error || "";
    document.getElementById("status-empty").hidden = Boolean(view.error) || !answer || !found.empty;
    rowsRoot.hidden = Boolean(view.error) || !answer || found.empty;
    // The chips and the filter apply together; the chips count what the filter leaves.
    const counts = home.chipCounts(answer ? answer.items : [], view.search);
    document.querySelectorAll("#status-chips [data-filter]").forEach((chip) => {
      chip.setAttribute("aria-pressed", String(chip.dataset.filter === view.filter));
      chip.querySelector(".nk-chip-count").textContent = String(counts[chip.dataset.filter]);
    });
    document.getElementById("status-nothing-tiles").replaceChildren(
      tile(say("filterAll"), String(counts.all)), tile(say("filterAttention"), String(counts.attention)), tile(say("filterReady"), String(counts.ready)));
    if (rowsRoot.hidden) {
      return;
    }
    document.getElementById("no-metrics").hidden = placeholder || home.metrics(answer.items) || !answer.items.some(home.hasNereid);
    // One entry per Nereid, then the reefs waiting for one (#2416); each group's header counts what the filter shows.
    const { shown, attention, good, unserved } = home.listed(answer.items, view.filter, view.search);
    const searching = Boolean(view.search.trim());
    const none = document.getElementById("status-none");
    none.hidden = shown.length > 0;
    none.textContent = searching ? say(view.filter === "all" ? "searchNone" : "searchNoneFiltered", { q: view.search.trim() }) : say("filterEmpty");
    for (const [key, id, text] of [["attention", "attention", "attentionCount"], ["good", "good", "goodGroup"], ["unserved", "unserved", "unservedGroup"]]) {
      const group = { attention, good, unserved }[key];
      const title = document.getElementById(`${id}-title`);
      title.textContent = say(text, { n: group.length });
      title.hidden = !group.length;
      document.getElementById(id).replaceChildren(...group.map(row));
    }
    mark();
  };

  // The row of the Nereid the item's pane shows is marked (aria-current).
  const mark = () => {
    for (const link of rowsRoot.querySelectorAll("a.nk-pane-row")) {
      const found = home.route(link.getAttribute("href"));
      const mine = Boolean(selected && found && found.reef === selected.reef && found.nereid === selected.nereid);
      if (mine) {
        link.setAttribute("aria-current", "true");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  };

  // Loading in place (#2946): before the first answer the Split is drawn at once on the skeleton's answer (status.js,
  // placeholder), under the kit's data-loading: the list's rows and, side by side, the item's header and cards. The
  // placeholders are out of a screen reader's way and cannot be chosen. A refresh of a list that shows data never brings
  // it back.
  const HELD = ["status-chips", "status-rows"];
  const hold = (on) => {
    for (const id of HELD) {
      const part = document.getElementById(id);
      part.toggleAttribute("inert", on);
      if (on) {
        part.setAttribute("aria-hidden", "true");
      } else {
        part.removeAttribute("aria-hidden");
      }
    }
  };

  const draw = () => {
    if (!view.answer && !view.error) {
      split.loading(splitRoot, true);
      hold(true);
      drawList(home.placeholder(), true);
      statusSkeleton(frame.two() || Boolean(home.route(window.location.hash)));
      return;
    }
    drawList(view.answer);
    hold(false);
    split.loading(splitRoot, false);
  };

  const load = async () => {
    if (view.loading) {
      return;
    }
    view.loading = true;
    draw();
    try {
      const response = await session.api.get("/v1/status");
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw refused(response, body, `/v1/status: ${response.status}`);
      }
      view.answer = body;
      view.error = null;
      view.ended = false;
      view.checked = new Date();
      statusItems = Array.isArray(body.items) ? body.items : [];
    } catch (error) {
      view.error = String((error && error.message) || error);
      view.ended = Boolean(error && error.code === SIGNIN_ENDED);
    } finally {
      view.loading = false;
      draw();
      redrawDetail();
      statusLoaded();
    }
  };

  const visible = () => document.visibilityState === "visible" && !document.getElementById("status").hidden;
  document.getElementById("refresh").append(icons.icon(document, "refresh"));
  document.getElementById("refresh").addEventListener("click", load);
  document.getElementById("status-retry").addEventListener("click", retried(document.getElementById("status-error"), session, load));
  document.getElementById("search-icon").append(icons.icon(document, "search"));
  document.getElementById("status-nothing-icon").append(icons.icon(document, "status"));
  document.getElementById("detail-widen").append(icons.icon(document, "fullscreen"), icons.icon(document, "fullscreen-exit"));
  document.getElementById("detail-close").append(icons.icon(document, "close"));
  for (const chip of document.querySelectorAll("#status-chips [data-filter]")) {
    chip.addEventListener("click", () => {
      view.filter = chip.dataset.filter;
      draw();
    });
  }
  // The filter by name filters on every keystroke; Escape empties it. The text lives in the screen's state only.
  const field = document.getElementById("search-text");
  field.addEventListener("input", () => {
    view.search = field.value;
    draw();
  });
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && field.value) {
      event.preventDefault();
      field.value = "";
      view.search = "";
      draw();
    }
  });
  searchClears.set("status", [() => {
    if (view.search) {
      field.value = "";
      view.search = "";
      draw();
    }
  }]);
  // A click on the chosen row leaves nothing chosen; on another row, its link chooses it.
  rowsRoot.addEventListener("click", (event) => {
    const link = event.target.closest("a.nk-pane-row");
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    if (link.getAttribute("aria-current") === "true") {
      event.preventDefault();
      leave();
    } else {
      view.closed = false;
    }
  });
  document.querySelector("#status-empty .empty-icon").append(icons.icon(document, "hexagon"));
  copies(document.getElementById("copy"), document.getElementById("empty-command"), icons);
  // The default scrape interval, which the API's signals cache follows (the metrics Mandate's status.query.scrapeInterval, api/signals.py, #2187, #2199).
  window.setInterval(() => visible() && liveUpdates() && load(), 30000);
  document.addEventListener("visibilitychange", () => {
    if (visible() && liveUpdates() && (!view.checked || Date.now() - view.checked.getTime() > 30000)) {
      load();
    }
  });
  pullToRefresh(home, load);
  redrawStatus = draw;
  markSelected = mark;
  return {
    load,
    frame,
    // The Nereid side by side shows while none is chosen: the first needing attention, until the person leaves nothing chosen
    // or Settings turns "Open the first item" off (#2951).
    first: () => (frame.first() && !view.closed ? home.firstPick(statusItems) : null),
    // The menu's Status opens the list fresh: its first pick again.
    fresh: () => { view.closed = false; },
  };
}

// The Environments (#2304, spec 0014), a destination of the navigation, on the kit's Split frame (#2945): at the left the
// list of the Environments a person sees (GET /v1/environment/environments, kept per person by the API, ADR 0015) under
// a one-line summary, a filter by name and the chips, problems first; at the right the one chosen, at
// #/environments/<name>: its header (name, state, owner, the facts, the upgrade's notice), then its health's tiles and
// its Workloads (GET /v1/environment/workloads, the Releases delivered to it) in a table, with its details in the side
// column. Side by side the list opens with its first item chosen; a click on the chosen row or on close leaves nothing
// chosen. A narrow frame shows one pane, and the shell's back arrow returns to the list. Both answers are asked together,
// on opening, on refresh and every 30 s while the screen is visible.
function environmentsScreen(session, icons, home, envs, split, states) {
  const storage = () => window.localStorage;
  // cpu: the signals route's "workloads" of the Environment shown (#2305), null while none (no metrics, a failure).
  // closed: the person left nothing chosen (the close button, a click on the chosen row), so a wide frame picks no first item.
  const state = { environments: null, workloads: [], cpu: null, healths: {}, versions: {}, error: null, checked: null, loading: false, name: null, picked: null, shown: null, missing: false, closed: false, placeholder: false, signalling: false, projects: null, servesOpen: new Set(), deployers: null, deployersFor: null, deployersGen: 0, binding: null, teamRights: new Map(), teaming: false };
  // placeholder: the skeleton is being drawn (#2946); signalling: the signals of what is shown were asked and not answered yet.
  // ReefMissing: the instance does not serve the environment reef.
  // manual: Manual updates, kept per device; frozen: the answers on screen in Manual ({environments, workloads}), null in Live.
  const UPDATES = "nereus.updates.environments";
  const keptManual = () => {
    try {
      return storage().getItem(UPDATES) === "manual";
    } catch {
      return false;
    }
  };
  const listView = { filter: "all", search: "", manual: keptManual(), frozen: null };
  // Group by and Sort (#3297, listview.js), kept on the device: Status and Name ascending by default.
  const LV = envs.listview;
  const KEPT_VIEW = { group: "nereus.environments.group", sort: "nereus.environments.sort" };
  const keptView = (key) => {
    try {
      return storage().getItem(key);
    } catch {
      return null;
    }
  };
  const keepView = (key, value) => {
    try {
      storage().setItem(key, value);
    } catch {
      // No storage: the choice holds for this page.
    }
  };
  listView.group = LV.groupOf(keptView(KEPT_VIEW.group), envs.ENV_GROUPS, envs.ENV_GROUP_DEFAULT);
  listView.sort = LV.sortOf(keptView(KEPT_VIEW.sort), envs.ENV_SORTS);
  const GROUP_WORDS = { none: "groupNone", project: "groupProject", mandate: "groupMandate", status: "groupStatus", expiry: "groupExpiry" };
  const SORT_WORDS = { name: "sortName", serves: "sortServes", expires: "sortExpires", status: "sortStatus" };
  const dirWord = (dir) => say(dir === "asc" ? "dirAscWord" : "dirDescWord");
  const listRoot = document.getElementById("env-rows");
  // Nothing chosen: the route becomes the list's, and the item's pane says so.
  const leave = () => {
    state.closed = true;
    if (state.name) {
      window.location.hash = envs.envHash(null);
    } else {
      draw();
    }
  };
  // The Split frame (split.js): its own width says whether the list and the item sit side by side. Side by side the item
  // shown is the one the route names, else the first pick (the first needing attention, else the first), which the URL
  // does not name.
  const frame = split.splitFrame(document.getElementById("env-split"), {
    words: () => ({ widen: say("splitWiden"), narrow: say("splitNarrow") }),
    onClose: leave,
    onLayout: () => draw(),
  });
  const wide = () => frame.two();

  const underlined = (tag, className, name, text) => named(tag, className, name, envs.marked(name, text));
  // A state, a dot and a word in its tone: Ready is ok, a failure warns, on its way (going up, deleting, under pressure) and expired are neutral.
  const TONES = { ready: "ok", attention: "warn", waiting: "neutral" };
  const stated = (text, tone) => {
    const mark = element("span", "nk-item-state", text);
    mark.dataset.tone = tone;
    return mark;
  };
  const STATE_WORDS = { failing: "stateFailing", pressure: "statePressure", up: "stateUp", deleting: "deletingState", ready: "stateReady", expired: "expiredState" };
  const stateOf = (row) => {
    const key = envs.bucket(row);
    return { key, text: say(STATE_WORDS[key]) };
  };
  // An Environment's state is the NDS state chip (#3515), the same in its row and in its head.
  const envChip = (found, into = null) => states.stateChip(document, found.key, found.text, into);

  // A row of the list (#2945): an icon tile, the name, the state at the end and one line (owner, Workloads, what needs
  // attention, then nodes, CPU and memory when its health is known, and the time to expiry).
  const subtitleWords = {
    workloads: (n) => counted("workloads", n), attention: (n) => counted("envAttention", n),
    expires: (t) => say("expiresIn", { t }), expired: (t) => say("expiredAgo", { t }), expiredNow: say("expiredNow"),
  };
  // The Serves column (#3297): its one Project's NAME, else how many it serves.
  const servesText = (row) => {
    const found = envs.servedLabel(row, state.projects);
    return found.name || (found.count === 1 ? say("servesOne") : found.count ? say("servesMany", { n: found.count }) : say("servesNone"));
  };
  const envRow = (row, wide = false) => {
    const link = element("a", "nk-pane-row");
    link.href = envs.envHash(row.name);
    link.toggleAttribute("data-dim", row.expired);
    const tile = element("span", "nk-pane-row-tile");
    // Its Nereid's icon (#3160), from GET /v1/status: k3d and vCluster look different.
    tile.append(icons.icon(document, envs.iconOf(row, home.nereids(statusItems))));
    const found = stateOf(row);
    if (wide) {
      // The wide list (#3297): a cell under each column title, Name, Serves, Expires and Status.
      link.dataset.wide = "";
      const serves = element("span", "env-cell", servesText(row));
      serves.title = serves.textContent;
      const expires = element("span", "env-cell", row.expired ? say("expiredState") : row.expires ? say("inTime", { t: row.expires }) : say("expiresNever"));
      link.append(tile, underlined("span", "nk-pane-row-name", row.name, listView.search), serves, expires, envChip(found));
    } else {
      // One line, cut when it does not fit: the whole of it on hover.
      const meta = element("span", "nk-pane-row-meta", envs.rowMeta(row, subtitleWords));
      meta.title = meta.textContent;
      link.append(tile, underlined("span", "nk-pane-row-name", row.name, listView.search), envChip(found), meta);
    }
    // Its ⋮ (#3200), beside the link, never inside it: the same menu as the item's header.
    const item = element("div", "nk-pane-row-wrap");
    const more = element("button", "nk-icon-action nk-pane-row-more");
    more.type = "button";
    more.setAttribute("aria-haspopup", "menu");
    more.setAttribute("aria-label", say("rowActions", { name: row.name }));
    more.append(icons.icon(document, "more"));
    more.addEventListener("click", () => moreOf(more, row.name));
    item.append(link, more);
    return item;
  };

  // A tile (#2945): a label over a number, with a note beside it and a meter under it when it has them.
  const tile = (label, value, { id = "", missing = false, level = "", note = "", percent = null } = {}) => {
    const box = element("div", "nk-tile");
    if (id) {
      box.id = id;
    }
    const shown = element("b", "nk-tile-value", value);
    shown.toggleAttribute("data-missing", missing);
    // A number alone says its level in its colour; with a meter, the meter says it.
    if (level && percent === null) {
      shown.dataset.level = level;
    }
    box.append(element("span", "nk-tile-label", label), shown);
    if (note) {
      box.append(" ", element("small", "nk-tile-note", note));
    }
    if (percent !== null) {
      const bar = element("div", "nk-meter");
      bar.setAttribute("role", "meter");
      bar.setAttribute("aria-label", label);
      bar.setAttribute("aria-valuemin", "0");
      bar.setAttribute("aria-valuemax", "100");
      bar.setAttribute("aria-valuenow", String(percent));
      bar.dataset.level = level;
      const fill = element("span", "nk-meter-fill");
      fill.style.width = `${Math.min(100, percent)}%`;
      bar.append(fill);
      box.append(bar);
    }
    return box;
  };
  // The health card (#2306, spec 0014): healthy or under pressure and why, then nodes, pods pending and the two meters
  // (amber above 70%, red above 85%), "no data" for what is missing.
  const meterTile = (id, label, found) => (found.percent === null
    ? tile(label, say("noData"), { id, missing: true })
    : tile(label, `${found.percent}%`, { id, level: found.level, note: say(found.source === "quota" ? "ofQuotaShort" : "ofCapacityShort"), percent: found.percent }));
  const drawHealth = (found) => {
    const card = document.getElementById("env-health");
    card.hidden = !found || found.state === null;
    if (card.hidden) {
      return;
    }
    card.dataset.level = found.level;
    document.getElementById("env-health-state").textContent = say(found.state === "pressure" ? "healthPressure" : "healthHealthy");
    const reason = document.getElementById("env-health-reason");
    reason.hidden = !found.reason;
    reason.textContent = found.reason || "";
    document.getElementById("env-health-tiles").replaceChildren(
      tile(say("healthNodes"), found.nodes ?? say("noData"), { id: "env-health-nodes", missing: found.nodes === null, level: found.nodesLevel }),
      tile(say("healthPending"), found.pending === null ? say("noData") : String(found.pending), { id: "env-health-pending", missing: found.pending === null, level: found.pending ? "warning" : "ok" }),
      meterTile("env-health-cpu", say("healthCpu"), found.cpu),
      meterTile("env-health-memory", say("healthMemory"), found.memory),
    );
  };

  // A Workload's line of the table opens its screen (#2305). Its RED at the edge (#2308): 0.40/s  0% 5xx  p95 180ms, the
  // 5xx marked when above zero, a Workload with no route saying so; its sparkline is its requests or its CPU of the last hour.
  const edgeLine = (row) => {
    if (!row.edge) {
      return element("span", "nk-mono-line", say("noRoute"));
    }
    const line = element("span", "nk-mono-line");
    const errors = element("span", "nk-mono-errors", say("errors5xx", { v: row.edge.errors }));
    errors.toggleAttribute("data-failing", row.edge.failing);
    line.append(element("span", "red-rate", row.edge.rate), errors, element("span", "red-p95", `p95 ${row.edge.p95}`));
    return line;
  };
  const workloadLine = (row) => {
    const line = element("tr");
    line.dataset.level = row.level;
    const name = element("td");
    const link = underlined("a", "nk-table-link", row.name, "");
    link.href = envs.workloadHash({ environment: state.shown, workload: row.name, range: "1h" });
    name.append(link);
    const phase = element("td");
    phase.append(stated(row.phase, TONES[row.level]));
    if (row.reason) {
      phase.append(element("span", "nk-table-note", row.reason));
    }
    const edge = element("td");
    edge.append(edgeLine(row));
    const last = element("td", "nk-table-spark");
    const spark = sparkline(home, row.series);
    if (spark) {
      last.append(spark);
    }
    line.append(name, element("td", "", row.version || "—"), phase, edge, last);
    return line;
  };

  // The list's last line (#2737), in Manual only: the changes a tap applies. Live or Manual and the time of the last read
  // are the status bar's (#2944).
  const drawMode = (pending) => {
    const read = Boolean(state.environments) && !state.error && !state.placeholder;
    // While the first answer is on its way (#2948): the mode is known, the time of the last read is not. A read that
    // failed after one that worked keeps the line with the time of the last answer (#3255).
    const seen = Boolean(state.environments && state.checked) && !state.placeholder;
    const mode = { on: !listView.manual && liveUpdates(), updated: seen && !listView.manual ? state.checked : null };
    shellLive("environments", seen || (state.placeholder && !state.error) ? mode : null);
    document.getElementById("env-live").hidden = !read || !listView.manual;
    const apply = document.getElementById("env-pending");
    apply.hidden = !listView.manual;
    apply.dataset.pending = String(pending > 0);
    apply.querySelector(".env-pending-text").textContent = pending ? counted("pending", pending) : say("pendingNone");
  };

  // The Environment the item's pane shows: the route's; else, side by side and until the person leaves nothing chosen,
  // the first pick, kept while it is still there.
  const pick = (rows) => {
    if (state.name) {
      return state.name;
    }
    // Open the first item (#2951): Settings may turn the first pick off.
    if (!frame.first() || state.closed) {
      return null;
    }
    const live = rows.filter((row) => !row.expired);
    if (!live.some((row) => row.name === state.picked)) {
      const first = envs.listGroups(live);
      state.picked = (first.attention[0] || first.good[0] || { name: null }).name;
    }
    return state.picked;
  };
  // The row of the Environment the item's pane shows is marked (aria-current).
  const mark = (shownName) => {
    for (const link of listRoot.querySelectorAll("a.nk-pane-row")) {
      if (shownName && link.getAttribute("href") === envs.envHash(shownName)) {
        link.setAttribute("aria-current", "true");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  };

  const drawList = (rows, pending = 0) => {
    const { live, expired } = envs.split(rows);
    const found = envs.overview(rows);
    // The summary, one line: what needs attention, how many are ready and when the list was read.
    const summary = document.getElementById("env-summary");
    summary.dataset.level = state.error ? "attention" : found.level;
    summary.setAttribute("aria-busy", String(state.loading));
    document.getElementById("env-refresh").setAttribute("aria-busy", String(state.loading));
    document.getElementById("env-summary-dot").dataset.tone = state.error ? "error" : { ready: "ok", waiting: "warn", attention: "warn" }[found.level];
    let title = say("allGood");
    if (state.error) {
      title = say("envFailed");
    } else if (found.attention) {
      title = counted("envAttention", found.attention);
    }
    document.getElementById("env-summary-title").textContent = (state.environments || state.error) && !state.placeholder ? title : say("loading");
    const read = state.environments && !found.empty && !state.error;
    const line = document.getElementById("env-summary-line");
    // The skeleton's line (#2946) is a bar with no words: a space holds its place.
    line.textContent = state.placeholder ? "\u00a0" : [
      read && found.ready ? say("chipReady", { n: found.ready }) : "",
      state.checked ? say("checkedShort", { time: state.checked.toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit" }) }) : "",
    ].filter(Boolean).join(" · ");
    // One line, cut when it does not fit: the whole of it on hover.
    line.title = state.placeholder ? "" : line.textContent;
    drawMode(pending);
    document.getElementById("env-error").hidden = !state.error;
    errorBox(document.getElementById("env-error"), Boolean(state.error) && state.ended);
    document.getElementById("env-error-reason").textContent = state.ended ? "" : state.error || "";
    const none = !rows.length;
    document.getElementById("env-empty").hidden = Boolean(state.error) || !state.environments || !none;
    listRoot.hidden = Boolean(state.error) || !state.environments || none;
    // The chips and the filter apply together; the chips count what the filter leaves. Expired holds the expired ones,
    // which are in no other chip.
    const searched = envs.filtered(live, "all", listView.search);
    const gone = envs.filtered(expired, "all", listView.search);
    const counts = envs.chipCounts(searched);
    document.querySelectorAll("#env-chips [data-filter]").forEach((chip, index) => {
      chip.setAttribute("aria-pressed", String(chip.dataset.filter === listView.filter));
      chip.querySelector(".nk-chip-count").textContent = String([counts.all, counts.attention, counts.ready, gone.length][index]);
    });
    if (listRoot.hidden) {
      return;
    }
    const old = listView.filter === "expired";
    const wideList = listWide();
    const shown = old ? [] : envs.sortedRows(envs.byChip(searched, listView.filter), listView.sort);
    document.getElementById("env-none").hidden = old ? gone.length > 0 : shown.length > 0;
    drawView(wideList);
    // The groups chosen (#3297), each Environment once, in the order chosen; Status (the default): Attention, then Ready.
    const groupWords = {
      several: say("groupSeveral"), noProject: say("groupNoProject"), attention: "attention", ready: "ready", unknown: say("groupUnknown"),
      within: say("bandWithin"), days: say("bandDays"), never: say("bandNever"),
    };
    const status = listView.group === "status";
    document.getElementById("env-groups").replaceChildren(...envs.listedGroups(shown, listView.group, { projects: state.projects, words: groupWords }).flatMap((group) => {
      const rowsOf = element("div", "env-group");
      rowsOf.replaceChildren(...group.rows.map((row) => envRow(row, wideList)));
      if (group.label === null) {
        return [rowsOf];
      }
      const title = element("h3", "nk-group-title", status
        ? say(group.key === "attention" ? "envAttentionGroup" : "readyGroup", { n: group.rows.length })
        : say("envGroupTitle", { label: group.label, n: group.rows.length }));
      // Status keeps the ids of the two groups it has always had.
      if (status) {
        [title.id, rowsOf.id] = { attention: ["env-attention-title", "env-attention"], good: ["env-good-title", "env-good"] }[group.key];
      }
      return [title, rowsOf];
    }));
    const past = document.getElementById("env-expired-title");
    past.textContent = say("expiredGroup", { n: gone.length });
    past.hidden = !old || !gone.length;
    document.getElementById("env-expired").hidden = past.hidden;
    document.getElementById("env-expired").replaceChildren(...(old ? envs.sortedRows(gone, listView.sort).map((row) => envRow(row, wideList)) : []));
  };

  // The list is wide when it has a tablet's width to itself (the mockup's listWide): its column titles show and sort.
  const listWide = () => !wide() && document.getElementById("env-list").clientWidth >= 600;
  // The Group by and Sort chips, and the wide list's column titles, on the same state (#3297).
  const sortChip = document.getElementById("env-sort");
  const groupChip = document.getElementById("env-group");
  const drawView = (wideList) => {
    const field = say(SORT_WORDS[listView.sort.key]);
    sortChip.replaceChildren(element("span", "", say("envSortChip", { f: field })), icons.icon(document, listView.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", say("envSortLabel", { f: field, d: dirWord(listView.sort.dir) }));
    sortChip.title = sortChip.getAttribute("aria-label");
    groupChip.textContent = listView.group === "none" ? say("envGroupBy") : say("envGroupChip", { f: say(GROUP_WORDS[listView.group]) });
    groupChip.setAttribute("aria-pressed", String(listView.group !== "none"));
    const cols = document.getElementById("env-cols");
    cols.hidden = !wideList;
    cols.replaceChildren(...(wideList ? [element("span"), ...envs.ENV_SORTS.map((key) => {
      const head = element("span", "env-col");
      head.setAttribute("role", "columnheader");
      const order = LV.ariaSort(listView.sort, key);
      if (order) {
        head.setAttribute("aria-sort", order);
      }
      const next = LV.nextSort(listView.sort, key);
      const button = element("button", "env-col-sort");
      button.type = "button";
      button.dataset.sort = key;
      button.title = say("envSortColumn", { f: say(SORT_WORDS[key]), d: dirWord(next.dir) });
      button.append(element("span", "", say(SORT_WORDS[key])), icons.icon(document, order === "descending" ? "arrow-downward" : "arrow-upward"));
      head.append(button);
      return head;
    })] : []));
  };
  const sorted = (next) => {
    listView.sort = next;
    keepView(KEPT_VIEW.sort, `${next.key}:${next.dir}`);
    draw();
  };
  sortChip.addEventListener("click", async () => {
    const { menu } = await kit();
    const words = { fields: Object.fromEntries(envs.ENV_SORTS.map((key) => [key, say(SORT_WORDS[key])])), dirNames: { asc: say("dirAsc"), desc: say("dirDesc") } };
    const picked = await menu(sortChip, LV.sortMenu(envs.ENV_SORTS, listView.sort, words));
    if (picked) {
      sorted(LV.nextSort(listView.sort, picked));
    }
  });
  groupChip.addEventListener("click", async () => {
    const { menu } = await kit();
    const labels = Object.fromEntries(envs.ENV_GROUPS.map((key) => [key, say(GROUP_WORDS[key])]));
    const picked = await menu(groupChip, LV.groupMenu(envs.ENV_GROUPS, listView.group, labels));
    if (picked) {
      listView.group = picked;
      keepView(KEPT_VIEW.group, picked);
      draw();
    }
  });
  document.getElementById("env-cols").addEventListener("click", (event) => {
    const button = event.target.closest("[data-sort]");
    if (button) {
      sorted(LV.nextSort(listView.sort, button.dataset.sort));
      document.querySelector(`#env-cols [data-sort="${button.dataset.sort}"]`).focus();
    }
  });

  // What it serves (ADR 0041, #3291; the full card of #3297): the Projects by their NAMEs from the person's own tree (an
  // id when it does not hold one), grouped by their top-level Project ("nereus · 7"), each row its NAME over its parents'
  // path, cut in the middle when it does not fit; the first five, and "Show all N" in place. Edit opens the edit form.
  const servedPaths = new ResizeObserver((entries) => entries.forEach((entry) => fitPath(entry.target)));
  const fitPath = (line) => {
    const cuts = envs.pathCuts(JSON.parse(line.dataset.segments || "[]"));
    for (const cut of cuts) {
      line.textContent = cut.join(" › ");
      if (line.scrollWidth <= line.clientWidth) {
        return;
      }
    }
  };
  const drawServes = (item) => {
    const box = document.getElementById("env-serves");
    box.hidden = !item;
    servedPaths.disconnect();
    if (!item) {
      return;
    }
    const open = state.servesOpen.has(item.metadata.name);
    const card = envs.servesCard(item, state.projects, open);
    // What the API says of each Project's team (#3444): none while the one Environment is not read, or without the reefs.
    const read = state.deployers && state.deployers.name === item.metadata.name ? state.deployers.rows : null;
    const deployers = envs.deployersView(read, state.projects);
    const counted = card.count === 1 ? say("servesOne") : card.count ? say("servesMany", { n: card.count }) : say("servesNone");
    document.getElementById("env-serves-title").textContent = say("servesTitle", { n: counted });
    document.getElementById("env-serves-edit").dataset.name = item.metadata.name;
    const stuck = document.getElementById("env-serves-stuck");
    stuck.hidden = !deployers.stuck.length;
    // Finding 26 (#3417): a Project stuck because its team does not exist gets New team for it, for who may create a team
    // there, in place of Bind again, which cannot help until the team exists; Bind again stays for any other.
    const missing = missingTeams(read, deployers.stuck);
    const offered = missing.filter((each) => teamRight(each.id));
    const binds = deployers.stuck.length > offered.length;
    // Drawn again only when what it says changes, so a poll's draw keeps the button, its focus and the live region quiet.
    const key = JSON.stringify([item.metadata.name, deployers.stuck, say("deployBind"), offered]);
    if (stuck.dataset.key !== key) {
      stuck.dataset.key = key;
      stuck.replaceChildren(...(deployers.stuck.length ? [
        element("p", "env-serves-stuck-title", say(deployers.stuck.length === 1 ? "deployStuckOne" : "deployStuckMany", { n: deployers.stuck.length })),
        ...deployers.stuck.map((each) => element("p", "env-serves-stuck-line", `${each.path}: ${each.reason}`)),
        ...offered.map((each) => Object.assign(element("button", "nk-fold env-serves-team", say("deployNewTeam", { p: each.path })), {
          type: "button", onclick: (event) => newTeamFor(event.currentTarget, item.metadata.name, each),
        })),
        ...(binds ? [Object.assign(element("button", "nk-fold env-serves-bind", say("deployBind")), { type: "button", id: "env-serves-bind", onclick: () => bindAgain(item.metadata.name) })] : []),
      ] : []));
    }
    // data-can-team: whether can-i answered for every Project whose team is missing (yes when one may be made, no when
    // none; "" while asked), for who waits on it.
    const rights = missing.map((each) => state.teamRights.get(each.id));
    stuck.dataset.canTeam = !missing.length || rights.some((each) => each === null || each === undefined) ? "" : rights.includes(true) ? "yes" : "no";
    for (const button of stuck.querySelectorAll(".env-serves-team")) {
      button.disabled = Boolean(state.binding || state.teaming);
    }
    const bind = document.getElementById("env-serves-bind");
    if (bind) {
      bind.disabled = Boolean(state.binding);
    }
    const rows = document.getElementById("env-serves-rows");
    rows.hidden = !card.count;
    const lines = [];
    rows.replaceChildren(...card.groups.flatMap((group) => {
      const list = element("ul", "nk-list");
      list.replaceChildren(...group.rows.map((row) => {
        const li = element("li");
        const line = element("div", "nk-row");
        const text = element("span", "nk-row-text");
        text.append(element("span", "nk-row-title", row.name));
        const path = element("span", "nk-row-line", row.parents.length ? row.parents.join(" › ") : row.root ? say("servesRoot") : "");
        if (row.parents.length) {
          path.dataset.segments = JSON.stringify(row.parents);
          lines.push(path);
        }
        text.append(path);
        line.title = [...row.parents, row.name].join(" › ");
        line.append(element("span", "nk-pick-tile", row.letters), text);
        const deploy = deployers.tags[row.id];
        if (deploy) {
          line.append(deployTag(deploy));
        }
        li.append(line);
        return li;
      }));
      return [element("h4", "env-serves-group", say("servesGroup", { root: group.root, n: group.count })), list];
    }));
    for (const line of lines) {
      fitPath(line);
      servedPaths.observe(line);
    }
    const fold = document.getElementById("env-serves-fold");
    fold.hidden = !card.fold;
    fold.textContent = card.fold ? (card.fold.open ? say("servesFewer") : say("servesAll", { n: card.fold.count })) : "";
    fold.setAttribute("aria-expanded", String(Boolean(card.fold && card.fold.open)));
    fold.dataset.name = item.metadata.name;
    const rule = document.getElementById("env-serves-rule");
    rule.textContent = card.why ? say({ organization: "servesOrganization", nobody: "servesNobody" }[card.why] || "servesOther") : say("servesRule");
    if (read && !card.why) {
      rule.append(" ", element("b", "", say("deployYes")), `: ${say("deployRule")}`);
    }
  };
  // The stuck Projects whose team does not exist (finding 26): the API's reason for them, "the team <NAME> does not
  // exist" (environment_deployers.no_team), with the row's NAME; {id, path, name} each.
  const missingTeams = (rows, stuck) => {
    const byProject = new Map((Array.isArray(rows) ? rows : []).map((row) => [row && row.project, row]));
    return stuck.flatMap((each) => {
      const row = byProject.get(each.id);
      const name = row && typeof row.name === "string" ? row.name : "";
      return name && row.reason === `the team ${name} does not exist` ? [{ id: each.id, path: each.path, name }] : [];
    });
  };
  // can-i create teams/teams at a Project (#3417), asked once per Project per read of the Environment (readDeployers
  // clears them) and fail closed: an error or no answer in 10 s is no until the next read; the card draws again once it
  // answers.
  const teamRight = (project) => {
    if (!teamForm) {
      return false;
    }
    if (!state.teamRights.has(project)) {
      state.teamRights.set(project, null);
      const question = { verb: "create", reef: "teams", kinds: "teams", owner: { kind: "project", id: project } };
      const late = new Promise((done) => {
        window.setTimeout(() => done(null), 10000);
      });
      Promise.race([session.api.post("/v1/authorization/can-i", question).then((response) => (response.ok ? response.json() : null)), late]).catch(() => null).then((body) => {
        state.teamRights.set(project, Boolean(body && body.allowed === true));
        draw();
      });
    }
    return state.teamRights.get(project) === true;
  };
  // New team for <project>: the team's form with its Owner and Name set; once made, the card binds again by itself and
  // says both.
  // The buttons wait while the form is open (#3417 review): a second click would only meet AlreadyExists.
  const newTeamFor = async (from, name, missing) => {
    if (state.binding || state.teaming || !teamForm) {
      return;
    }
    state.teaming = true;
    draw();
    let made = null;
    try {
      made = await teamForm.newTeam(from, { owner: { kind: "Project", id: missing.id }, name: missing.name, path: missing.path, locked: true });
    } finally {
      state.teaming = false;
      draw();
    }
    if (made) {
      await bindAgain(name, (text) => teamForm.told(here(), made, text));
    }
  };
  // One tag at the end of a served row (#3444): Deploys, Can't deploy (titled with the API's reason) or Removed, a state
  // and so the NDS state chip (#3515), never outlined like a button.
  const deployTag = ({ state: kind, reason }) => {
    const tag = states.stateChip(document, kind, say({ bound: "deployYes", notBound: "deployNo", removed: "deployGone" }[kind]));
    tag.classList.add("env-deploy");
    tag.dataset.deploy = kind;
    tag.title = { bound: say("deployYesWhy"), notBound: reason, removed: say("deployGoneWhy") }[kind];
    return tag;
  };
  // The one Environment, for what the list does not carry (#3444): the answer's "deployers"; a failed read shows the card
  // without tags. Asked once per Environment and per load.
  const readDeployers = async (name) => {
    state.teamRights.clear();
    state.deployersFor = name;
    state.deployersGen += 1;
    const mine = state.deployersGen;
    let rows = null;
    try {
      const answer = await ask(envPath(name));
      rows = Array.isArray(answer.deployers) ? answer.deployers : null;
    } catch {
      rows = null;
    }
    // An answer of an older read (before a bind, or of another Environment) is dropped.
    if (state.deployersGen === mine && state.deployersFor === name) {
      state.deployers = rows === null ? null : { name, rows };
      draw();
    }
  };
  // Bind again: apply the Environment again, unchanged, as `nereus environment apply` does; the API writes only what is
  // missing. The snack names each Project that turned bound. One at a time: the button stays disabled while it runs.
  const bindAgain = async (name, said = null) => {
    if (state.binding) {
      return;
    }
    state.binding = name;
    state.deployersGen += 1;
    const mine = state.deployersGen;
    draw();
    try {
      const { snack } = await kit();
      const now = await ask(envPath(name));
      const spec = now && now.object && now.object.spec;
      if (!spec) {
        throw new Error(`${envPath(name)}: no spec`);
      }
      // The ones the person saw cannot deploy, or the ones the fresh read says cannot, whichever the card held.
      const seen = state.deployers && state.deployers.name === name ? state.deployers.rows : null;
      const lost = [...new Map([...envs.deployersView(seen, state.projects).stuck, ...envs.deployersView(now.deployers, state.projects).stuck].map((each) => [each.id, each])).values()];
      await sent("PUT", envPath(name), { spec });
      const after = await ask(envPath(name));
      const bound = envs.deployersView(after.deployers, state.projects).tags;
      if (state.deployersGen === mine && state.deployersFor === name) {
        state.deployers = { name, rows: Array.isArray(after.deployers) ? after.deployers : null };
      }
      const turned = lost.filter((each) => bound[each.id] && bound[each.id].state === "bound");
      const text = turned.length ? turned.map((each) => say("deployBound", { p: each.path, env: name })).join("; ") : say(lost.length === 1 ? "deployStillOne" : "deployStill", { n: lost.length, env: name });
      if (said) {
        said(text);
      } else {
        snack(here(), text);
      }
    } catch (failure) {
      if (said) {
        said(failure.message);
      } else {
        (await kit()).snack(here(), failure.message);
      }
    } finally {
      const kept = document.activeElement;
      state.binding = null;
      draw();
      // The focus comes back only from where the bind left it: never pulled from a control the person moved to.
      const mine_ = !kept || kept === document.body || kept.id === "env-serves-bind";
      if (mine_ && document.getElementById("env-name").textContent === name) {
        const again = document.getElementById("env-serves-bind");
        const target = again && !again.hidden ? again : document.getElementById("env-serves-edit");
        target.focus();
      }
    }
  };
  document.getElementById("env-serves-edit").addEventListener("click", (event) => {
    edit(event.currentTarget, event.currentTarget.dataset.name, null);
  });
  document.getElementById("env-serves-fold").addEventListener("click", (event) => {
    const name = event.currentTarget.dataset.name;
    if (state.servesOpen.has(name)) {
      state.servesOpen.delete(name);
    } else {
      state.servesOpen.add(name);
    }
    draw();
  });

  const fact = (label, value) => {
    const box = element("div");
    box.append(element("dt", "", label), element("dd", "", value || "—"));
    return box;
  };
  const drawOne = (rows, name) => {
    document.getElementById("env-head").hidden = !name;
    document.getElementById("env-body").hidden = !name;
    document.getElementById("env-name").textContent = name || "";
    // Nothing chosen (#2945): the pane says so and shows the list's numbers, once the list was read.
    document.getElementById("env-nothing").hidden = Boolean(name) || !(state.environments || state.error);
    if (!name) {
      split.loading(document.getElementById("env-one"), false);
      // Ready, Attention, a newer Kubernetes and Expired (#3200); a tap on one with a chip applies its filter.
      const found = envs.nothingCounts(rows);
      const counted = (label, value, filter) => {
        const box = tile(label, String(value));
        if (!filter) {
          return box;
        }
        const button = element("button", "nk-tile");
        button.type = "button";
        button.dataset.filter = filter;
        button.append(...box.childNodes);
        button.addEventListener("click", () => {
          listView.filter = filter;
          draw();
          document.querySelector(`#env-chips [data-filter="${filter}"]`).focus();
        });
        return button;
      };
      document.getElementById("env-nothing-tiles").replaceChildren(
        counted(say("filterReady"), found.ready, "ready"), counted(say("filterAttention"), found.attention, "attention"),
        counted(say("newerVersion"), found.newer, ""), counted(say("filterExpired"), found.expired, "expired"));
      return;
    }
    const row = rows.find((each) => each.name === name);
    const known = Boolean(row);
    document.getElementById("env-icon").replaceChildren(icons.icon(document, envs.iconOf(row, home.nereids(statusItems))));
    // An Environment whose signals were asked and not answered yet (#2946) keeps its health card and its facts in place:
    // the item's pane alone is loading, on the skeleton's signals, and the arrival plays when its own are there.
    const waits = known && !state.placeholder && state.signalling && !(name in state.healths);
    const signals = waits ? envs.placeholder(name) : state;
    const pane = document.getElementById("env-one");
    if (waits) {
      split.loading(pane, true);
    }
    document.getElementById("env-health").toggleAttribute("inert", waits);
    // #2307: the Kubernetes version its Nereid wrote and a pending upgrade (information only).
    const k8s = known ? envs.kubernetes(signals.versions[name]) : null;
    const health = known ? envs.health(signals.healths[name]) : null;
    const workloads = envs.workloadRows(state.workloads, name, state.cpu, language);
    document.getElementById("env-owner").textContent = row ? row.owner : "";
    const chip = document.getElementById("env-chip");
    chip.hidden = !row;
    if (row) {
      envChip(stateOf(row), chip);
    }
    // The facts that identify it: its Nereid, its Kubernetes version, its nodes ready, its Workloads and its support date.
    const facts = document.getElementById("env-facts");
    facts.hidden = !known;
    facts.replaceChildren(...(known ? [
      fact(say("factNereid"), row.nereid), fact(say("factKubernetes"), k8s && k8s.version), fact(say("healthNodes"), health && health.nodes),
      fact(say("factWorkloads"), String(workloads.length)), fact(say("factSupported"), k8s && k8s.until),
      // Expires and Serves (#3297).
      fact(say("factExpires"), row.expired ? (row.ago && row.ago !== "0m" ? say("expiredAgo", { t: row.ago }) : say("expiredNow")) : row.expires ? say("inTime", { t: row.expires }) : say("expiresNever")),
      fact(say("factServes"), row.serves.length === 1 ? say("servesOne") : row.serves.length ? say("servesMany", { n: row.serves.length }) : say("servesNone")),
    ] : []));
    const upgrade = document.getElementById("env-upgrade");
    upgrade.hidden = !(k8s && k8s.upgrade);
    upgrade.textContent = k8s && k8s.upgrade ? say(k8s.until ? "upgradeUntil" : "upgradeAvailable", { latest: k8s.upgrade, version: k8s.version, until: k8s.until }) : "";
    const reason = document.getElementById("env-reason");
    reason.hidden = !(row && row.reason);
    reason.textContent = row ? (row.expired ? envs.timesShown(row.reason, (iso) => new Date(iso).toLocaleString(language, { ...hours(), day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })) : row.reason) : "";
    reason.dataset.tone = row ? TONES[envs.phaseLevel(row.phase)] : "neutral";
    const expiry = document.getElementById("env-expiry");
    expiry.hidden = !(row && row.expires && !row.expired);
    expiry.textContent = row && row.expires && !row.expired ? say("expiresWith", { t: row.expires }) : "";
    drawHealth(health);
    const missing = document.getElementById("env-missing");
    missing.hidden = !state.environments || known || Boolean(state.error);
    missing.textContent = say("envMissing", { name: name || "" });
    document.querySelector("#env-body .nk-side").hidden = !known;
    document.getElementById("env-details").replaceChildren(...(known ? [
      [say("detailOwner"), row.owner], [say("factNereid"), row.nereid], [say("detailVersion"), k8s && k8s.version], [say("detailNewest"), k8s && k8s.upgrade],
      [say("factSupported"), k8s && k8s.until], [say("detailExpires"), row.expired ? (row.ago && row.ago !== "0m" ? say("expiredAgo", { t: row.ago }) : say("expiredNow")) : row.expires && say("inTime", { t: row.expires })],
    ].flatMap(([label, value]) => [element("dt", "", label), element("dd", "", value || "—")]) : []));
    drawServes(known ? objectOf(name) : null);
    if (known && state.deployersFor !== name && state.binding !== name) {
      readDeployers(name);
    }
    // The Workloads, a table: the ones that need attention first.
    document.getElementById("wl-rows").hidden = !known;
    document.getElementById("wl-title").textContent = say("workloadsTitle", { n: workloads.length });
    document.getElementById("wl-empty").hidden = workloads.length > 0;
    document.getElementById("wl-table").hidden = workloads.length === 0;
    const { attention, good } = envs.groups(workloads);
    document.getElementById("wl-body").replaceChildren(...[...attention, ...good].map(workloadLine));
    if (!waits && !state.placeholder) {
      split.loading(pane, false);
    }
  };


  // The actions (#3200, for #3154, the rule of #3153): the FAB's New environment and Apply a file, the item's Copy
  // kubeconfig and ⋮, and each row's ⋮, through the kit (actions.js) and the API's PUT and DELETE. Each shows the command
  // the CLI runs for it. The snackbars sit on the frame, which stays while the rows are drawn again.
  const kit = () => import("/actions.js");
  const here = () => document.getElementById("env-split");
  const objectOf = (name) => (state.environments || []).find((each) => each && each.metadata && each.metadata.name === name) || null;
  const rowOf = (name) => envs.environmentRows(state.environments, state.workloads).find((each) => each.name === name) || { name, nereid: "", workloads: 0 };
  const envPath = (name) => `/v1/environment/environments/${encodeURIComponent(name)}`;
  const sent = async (method, path, body) => {
    const response = await session.api[method.toLowerCase()](path, body || undefined);
    const answer = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw refused(response, answer, `${method} ${path}: ${response.status}`);
    }
    return answer;
  };
  const copied = async (command) => {
    const { snack } = await kit();
    try {
      await navigator.clipboard.writeText(command);
      snack(here(), say("commandCopied"));
    } catch {
      snack(here(), say("copyRefused", { command }));
    }
  };
  const valueOf = (box) => box.querySelector("input").value.trim();
  // After a write, the list is read again, even in Manual and even while an answer asked before it is on its way.
  const reloaded = () => {
    listView.frozen = null;
    if (state.loading) {
      state.again = true;
    } else {
      load();
    }
  };
  // Edit and Extend expiry: a side sheet with the Projects it serves, the expiry, the name read-only, and the edited object
  // as the YAML `nereus environment apply --from-file` takes; Save sends that object (PUT).
  const edit = async (anchor, name, extend) => {
    const [{ sheet, snack, field, legend, checked }, { expiryField }, { dialogView, servesBlock }] = await Promise.all([kit(), import("/expiry.js"), import("/serves.js")]);
    const object = objectOf(name);
    if (!object) {
      snack(here(), say("envMissing", { name }));
      return;
    }
    const spec = object.spec || {};
    const created = object.metadata.creationTimestamp ? new Date(object.metadata.creationTimestamp) : null;
    // The Projects it serves, in the Serves card of New environment (#3296): ticked in the context panel's multi mode,
    // never typed. One that served Projects keeps one at least; one with none (an Organization's) may stay with none.
    const had = envs.servedIds(object);
    const serves = { ids: [...had], all: false };
    const servesBox = element("div", "env-sheet-serves");
    const warning = element("p", "env-srv-warn");
    warning.setAttribute("role", "status");
    const missing = element("p", "env-srv-missing", say("servesNeeded"));
    missing.setAttribute("role", "alert");
    const drawServes = () => {
      const view = dialogView(serves.ids, state.projects, serves.all);
      servesBox.replaceChildren(servesBlock(document, {
        view, active: context ? context.project() : null, required: had.length > 0,
        note: view.count ? "" : had.length ? say("servesNoneYet") : say("servesNoneKept"),
        canChange: Boolean(context),
      }));
      const stopped = envs.servesStopped(object, serves.ids, state.projects);
      warning.hidden = !stopped.length;
      warning.textContent = stopped.length ? say("servesStopped", { list: stopped.join(", ") }) : "";
      missing.hidden = Boolean(serves.ids.length) || !had.length;
    };
    missing.hidden = true;
    // The field starts on the end its Nereid wrote (spec.expires counts from the creation, the field from now); left as
    // it was, spec.expires is sent unchanged.
    const first = envs.expiryText(object);
    const expiry = expiryField(document, { value: first, since: created, field });
    const yaml = element("pre", "env-yaml");
    const untouched = () => expiry.element.querySelector("input").value === first;
    // The edit over a spec: the one read at the opening for the YAML shown, the one read again before the PUT, so a
    // change made meanwhile (an apply from the CLI) stays.
    const edited = (over = spec) => {
      const read = expiry.read();
      return envs.editedSpec(over, { projects: serves.ids, had, expires: untouched() || read.error ? over.expires : read.cli });
    };
    const drawn = () => {
      yaml.textContent = `# ${name}.yaml, the edited object\n${envs.objectYaml(name, edited())}`;
    };
    servesBox.addEventListener("click", (event) => {
      const changing = event.target.closest("[data-act='change']");
      if (changing && !changing.disabled && context) {
        context.chooseMany(changing, {
          values: serves.ids,
          pick: (ids) => {
            serves.ids = [...ids];
            drawServes();
            drawn();
          },
        }).then(() => {
          const again = servesBox.isConnected && servesBox.querySelector(".env-srv-foot [data-act='change']");
          if (again && !body.contains(document.activeElement)) {
            again.focus();
          }
        });
        return;
      }
      if (event.target.closest("[data-act='all']")) {
        serves.all = !serves.all;
        drawServes();
        servesBox.querySelector("[data-act='all']").focus();
      }
    });
    drawServes();
    const body = element("div", "env-sheet");
    body.append(legend(document), field(document, { name: "name", label: "Name", value: name, readonly: true, help: "A name stays: create a new one to rename" }), servesBox, missing, warning, expiry.element, yaml);
    body.addEventListener("input", drawn);
    drawn();
    if (extend) {
      window.setTimeout(() => expiry.element.querySelector("input").focus());
    } else if (extend === null) {
      // From the Serves card (#3297): on its Projects' Change (disabled with no context panel to choose from).
      window.setTimeout(() => {
        const change = servesBox.querySelector(".env-srv-foot [data-act='change']:not(:disabled)");
        if (change) {
          change.focus();
        }
      });
    }
    const saved = await sheet(anchor, {
      title: say("editTitle", { name }), body, verb: "Save", command: `nereus environment apply --from-file ${name}.yaml`,
      save: () => {
        if (!checked(body)) {
          return false;
        }
        if (had.length && !serves.ids.length) {
          missing.hidden = false;
          servesBox.querySelector(".env-srv-foot [data-act='change']").focus();
          return false;
        }
        if (!untouched() && expiry.read().error) {
          expiry.element.querySelector("input").focus();
          return false;
        }
        return true;
      },
    });
    if (!saved) {
      return;
    }
    try {
      const now = await ask(envPath(name));
      const answer = await sent("PUT", envPath(name), { spec: edited((now && now.object && now.object.spec) || spec) });
      snack(here(), `environments/${name} ${answer.result || "configured"}`);
      // The saved object, drawn at once from the answer (#3538, rule RL4), its deployers read again for the Projects it
      // serves now, then the list read again.
      if (answer.object && answer.object.metadata) {
        state.environments = envs.savedInto(state.environments, answer.object);
        state.checked = new Date();
        state.deployersFor = null;
        draw();
      }
      reloaded();
    } catch (failure) {
      snack(here(), failure.message);
    }
  };
  // Delete: the kit's confirmation, which asks to type the name when Workloads go with it; then DELETE.
  const remove = async (anchor, name) => {
    const { confirm, snack } = await kit();
    if (!await confirm(anchor, envs.deleteAsk(rowOf(name)))) {
      return;
    }
    try {
      await sent("DELETE", envPath(name));
      snack(here(), say("envDeleted", { name }));
      if (state.name === name || state.picked === name) {
        state.picked = null;
        leave();
      }
      reloaded();
    } catch (failure) {
      snack(here(), failure.message);
    }
  };
  // Events: the last two hours of this Environment's, from the API's events (the wall's own route).
  const events = async (anchor, name) => {
    const { sheet } = await kit();
    const list = element("ol", "env-events");
    list.append(element("li", "", say("loading")));
    ask(envs.eventsPath("2h")).then((answer) => {
      const mine = envs.envEvents(answer.items, name);
      list.replaceChildren(...(mine.length ? mine.map((each) => {
        const at = each.time ? new Date(each.time).toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit" }) : "";
        return element("li", "", [at, envs.eventKind(each.type), (each.data && each.data.message) || ""].filter(Boolean).join(" · "));
      }) : [element("li", "", say("envNoEvents"))]));
    }).catch((failure) => list.replaceChildren(element("li", "", failure.message)));
    const body = element("div", "env-sheet");
    body.append(list);
    await sheet(anchor, { title: say("eventsTitle", { name }), body, verb: "Done", command: "nereus environment events --since 2h" });
  };
  // Apply a file: the browser reads no path, so the sheet copies the command (owner, 2026-12-12).
  const applyFile = async (anchor) => {
    const { sheet, field, legend, checked } = await kit();
    const file = field(document, { name: "file", label: "File", value: "environment.yaml", required: true, help: "A YAML file, or a folder of them, one Environment per document" });
    const body = element("div", "env-sheet");
    body.append(legend(document), file);
    const command = () => `nereus environment apply --from-file ${valueOf(file) || "<file>"}`;
    if (await sheet(anchor, { title: "Apply a file", body, verb: "Copy", command, save: () => checked(body) })) {
      copied(command());
    }
  };
  // New environment (#3201): the dialog of steps (static/env-create.js), which reads the tenancy's Organizations and
  // Projects (the wall's routes) and the Mandates, and sends PUT, refused when it exists; a refusal stays in the dialog.
  // project: a Project's id to start with chosen (#3259, the Organizations' Project detail).
  const create = async (anchor, project = null) => {
    const [{ snack }, { newEnvironment }] = await Promise.all([kit(), import("/env-create.js")]);
    const items = (answer) => (answer && Array.isArray(answer.items) ? answer.items : []);
    const read = () => Promise.all([ask("/v1/tenancy/organizations"), ask("/v1/tenancy/projects"), ask("/v1/core/mandates")])
      .then(([organizations, projects, mandates]) => [items(organizations), items(projects), items(mandates), state.environments || []]);
    const taken = (state.environments || []).map((each) => each && each.metadata && each.metadata.name).filter(Boolean);
    // Once created, it says so and opens the new Environment, even when the dialog was closed while the PUT was on its way.
    const create = async (name, body) => {
      await sent("PUT", envPath(name), body);
      snack(here(), say("envCreated", { name }));
      window.location.hash = envs.envHash(name);
      reloaded();
    };
    // The name created, or nothing: the Organizations' Project detail reads its lists again on a name.
    // The context (#3296): its Organization is the one the Environment goes to, and its panel picks the Projects.
    return newEnvironment(anchor, { read, taken, create, project, context, lost: (message) => snack(here(), message) });
  };
  const acted = (id, anchor, name) => {
    const run = { new: () => create(anchor), apply: () => applyFile(anchor), edit: () => edit(anchor, name, false), extend: () => edit(anchor, name, true), events: () => events(anchor, name), delete: () => remove(anchor, name) }[id];
    if (run) {
      run();
    }
  };
  const moreOf = async (anchor, name) => {
    const { menu } = await kit();
    const picked = await menu(anchor, envs.itemGroups());
    if (picked) {
      acted(picked, anchor, name);
    }
  };
  // Create acts on the list (#3253, Material 3: the FAB is its screen's main action): an Environment open alone on one
  // pane takes the screen, so it declares none there; beside the list Create stays. Organizations' Invite, by contrast,
  // acts on the item open, so each screen decides, as Sessions does (#3237).
  envActor = {
    get actions() {
      const frame = document.getElementById("env-split");
      return frame && frame.dataset.panes === "one" && frame.dataset.pane === "item" ? [] : envs.ENV_ACTIONS;
    },
    act: (id) => acted(id, document.getElementById("shell-fab"), null) };
  const kubeButton = document.getElementById("env-kubeconfig");
  kubeButton.append(icons.icon(document, "copy"));
  kubeButton.setAttribute("aria-label", say("copyKubeconfig"));
  kubeButton.title = say("copyKubeconfig");
  kubeButton.addEventListener("click", () => copied(envs.kubeconfigCommand(document.getElementById("env-name").textContent)));
  const moreButton = document.getElementById("env-more");
  moreButton.append(icons.icon(document, "more"));
  moreButton.setAttribute("aria-label", say("moreActions"));
  moreButton.addEventListener("click", () => moreOf(moreButton, document.getElementById("env-name").textContent));

  // The wall (#2738, spec 0014's glass wall): a full-screen view for a TV at #/wall/environments, over the list, on a
  // fixed 1600 x 900 canvas scaled to the window. It opens on Overview: six numbers and up to eight tiles, failing
  // first; Live and History say they are coming (#2739, #2743). It always shows the last answer: Manual waits for the
  // wall's Settings (#2741).
  const wallView = { shown: false, tab: "overview", clock: null };
  // The main shot's own width (#3046): app.css reads its data-width, never a container query.
  split.measure(document.getElementById("wall-shot"), [1000]);
  // The wall's Settings (#2741, static/wall-settings.js): this device's, kept in localStorage; the tenancy's Organizations
  // and Projects read once when the wall opens (the filter's menus and names; #2962 will carry the owner's path instead);
  // a paused wall (updates "On refresh") keeps the rows and the time it was applied.
  const WS = envs.wallSettings;
  const readSettings = () => {
    try {
      return WS.load(window.localStorage.getItem(WS.KEY));
    } catch (error) {
      return WS.load(null);
    }
  };
  const wallSet = { s: readSettings(), organizations: [], projects: [], open: false, rotation: null, frozen: null, pending: 0, dragging: null, built: false };
  const directorCfg = () => WS.directorSettings(wallSet.s);
  const filtering = () => Boolean(wallSet.s.organization || wallSet.s.project);
  // The rows the wall shows: the filter's, and the ones applied last while paused (with the count of what changed since).
  const wallRows = (rows) => {
    const latest = WS.filterRows(rows, wallSet.s, wallSet.projects);
    if (wallSet.s.updates !== "refresh") {
      wallSet.frozen = null;
      wallSet.pending = 0;
      return latest;
    }
    if (!wallSet.frozen) {
      wallSet.frozen = { rows: latest, at: Date.now() };
    }
    wallSet.pending = WS.pending(wallSet.frozen.rows, latest);
    return wallSet.frozen.rows;
  };
  const wallRoot = document.getElementById("env-wall");
  const wallCanvas = document.getElementById("wall-canvas");
  const wallFull = document.getElementById("wall-full");
  const WALL_STATES = { failing: "wallStateFailing", pressure: "wallStatePressure", up: "wallStateUp", deleting: "deletingState" };
  // How many numbers a tile of each size shows (#2815): the bigger the tile, the more it says.
  const WALL_SHOWN = { xl: ["ready", "nodes", "cpu", "mem"], l: ["ready", "nodes", "cpu", "mem"], m: ["ready", "nodes"], s: ["ready"] };
  const WALL_LABELS = { ready: "wallReadyOf", nodes: "wallNodes", cpu: "wallCpu", mem: "wallMemory" };
  const wallTile = (row, size) => {
    const li = element("li");
    const link = element("a", "wall-tile");
    link.href = envs.envHash(row.name);
    // A tap puts it on Live's main shot (#2740); a click with a modifier still opens the Environment.
    link.addEventListener("click", (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
        return;
      }
      event.preventDefault();
      wallView.tab = "live";
      draw();
      wallLive.director = envs.director.bring(wallLive.director, row.name, Date.now(), directorCfg());
      drawLive();
      armDirector();
    });
    const key = envs.bucket(row);
    link.dataset.state = key;
    const line = element("span", "wall-tile-line");
    line.append(element("span", "wall-chip", WALL_STATES[key] ? say(WALL_STATES[key]) : "Ready"), element("span", "wall-tile-who", [row.nereid, row.owner].filter(Boolean).join(" · ")));
    link.append(element("span", "wall-tile-name", row.name), line);
    const numbers = envs.wallStats(row);
    // With no Workload, only that: no command, and no "0/0" among the stats.
    const wanted = WALL_SHOWN[size].filter((each) => each !== "ready" || row.workloads);
    if (!row.workloads) {
      link.append(element("span", "wall-tile-none", say("wallNoWorkloads")));
    }
    if (size === "s") {
      link.append(element("span", "wall-tile-meter", numbers.line));
    }
    const stats = element("span", "wall-stats");
    for (const each of wanted) {
      const stat = element("span", "wall-stat");
      stat.append(element("b", "", numbers[each]), element("small", "", say(WALL_LABELS[each])));
      stats.append(stat);
    }
    if (row.failing) {
      stats.append(element("em", "wall-tile-failing", say("wallTileFailing", { n: row.failing })));
    }
    link.append(stats);
    li.append(link);
    return li;
  };
  const NUMBER_TONES = { up: "info", ready: "ok", deleting: "warn", failing: "error" };

  // The Live tab (#2739): the director (static/director.js) picks the subject on the main shot from the feed of events,
  // polled every 5 s while the wall shows Live. The screen is keyed: the shot's elements are in the page and only their
  // text changes; the lower third's element is created when the director creates a lower third (the slide runs once),
  // and the shot fades only on a cut.
  const LIVE_POLL = 5000;
  const wallLive = { director: envs.director.initial(), feed: [], derived: [], memory: null, reading: 0, rows: [], poll: null, timer: null, token: 0, cuts: 0, failed: false, loaded: false, eventsKey: "", ids: new Set(), column: null, kept: {}, cards: new Map(), dragging: null };
  const LIVE_CHIPS = { up: "wallChipUp", deleting: "deletingState", failing: "wallStateFailing", pressure: "wallStatePressure" };
  const liveClock = (ms) => new Date(ms).toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit" });
  const sayLine = (line) => say(line.key, line.values);
  const setText = (node, text) => {
    if (node.textContent !== text) {
      node.textContent = text;
    }
  };
  const drawLower = (shot, found, now) => {
    const d = wallLive.director;
    // Quiet is drawn from the director's state; else the lower third it created.
    const want = d.quiet ? { key: "quiet", kind: "quiet" } : d.overlay ? { key: `o${d.overlay.key}`, kind: d.overlay.kind, event: d.overlay.event } : null;
    let lower = shot.querySelector(".wall-l3");
    if (!want) {
      if (lower) {
        lower.remove();
      }
      return;
    }
    if (!lower || lower.dataset.key !== want.key) {
      if (lower) {
        lower.remove();
      }
      lower = element("div", "wall-l3 in");
      lower.dataset.key = want.key;
      lower.append(element("span", "wall-l3-tag"), element("span", "wall-l3-msg"));
      shot.append(lower);
    }
    const tag = envs.eventTag(want.kind);
    lower.dataset.tone = tag.tone;
    setText(lower.querySelector(".wall-l3-tag"), say(tag.key));
    const msg = lower.querySelector(".wall-l3-msg");
    const text = want.kind === "quiet" ? say("wallQuiet", { n: d.quiet.ready, t: envs.duration(Math.max(0, now - d.quiet.since) / 1000) }) : `${found.name} · ${sayLine(envs.eventLine(want.event))}`;
    if (msg.textContent !== text) {
      msg.replaceChildren(...(want.kind === "quiet" ? [text] : [element("b", "", found.name), ` · ${sayLine(envs.eventLine(want.event))}`]));
    }
  };
  // The right column (#2740): the shots that left the main shot (static/director.js keeps the history, the pins and
  // bring-to-main), one card per subject, kept between draws so a hovered control, the focus and an animation survive a
  // tick: only the text that changes is written. The pins, the width and the item count are this device's (localStorage).
  const COLUMN_KEY = "nereus.wall.column";
  const column = envs.director;
  const readColumn = () => {
    let kept = {};
    try {
      kept = JSON.parse(window.localStorage.getItem(COLUMN_KEY)) || {};
    } catch (error) {
      kept = {};
    }
    const pins = Array.isArray(kept.pins) ? kept.pins.filter((name) => typeof name === "string") : [];
    return {
      pins,
      width: column.columnWidth(kept.width),
      count: column.columnCount(Number.isFinite(kept.count) ? kept.count : column.COLUMN.count, pins),
      pinMain: typeof kept.pinMain === "string" ? kept.pinMain : null,
    };
  };
  const saveColumn = () => {
    const c = wallLive.column;
    window.localStorage.setItem(COLUMN_KEY, JSON.stringify({ pins: c.pins, width: c.width, count: c.count, pinMain: wallLive.director.pinMain }));
  };
  const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canvasScale = () => wallCanvas.getBoundingClientRect().width / 1600 || 1;
  const newCard = (name) => {
    const card = element("div", "wall-card");
    card.dataset.subject = name;
    const line = element("div", "wall-card-line");
    line.append(element("span", "wall-card-name"), element("span", "wall-chip"));
    const tag = element("div", "wall-card-tag");
    tag.append(element("b"), element("span"));
    const pin = element("button", "wall-ctl wall-card-pin");
    pin.type = "button";
    pin.dataset.pin = name;
    pin.append(icons.icon(document, "push-pin"));
    const bring = element("button", "wall-ctl wall-card-bring");
    bring.type = "button";
    bring.dataset.bring = name;
    bring.append(icons.icon(document, "open-in-full"));
    card.append(pin, bring, line, element("div", "wall-card-who"), element("div", "wall-card-hl"), element("div", "wall-card-small"), tag, element("div", "wall-card-events"));
    return card;
  };
  const eventLines = (events) => events.map((each) => {
    const line = element("div", "wall-shot-event");
    line.dataset.tone = envs.eventTag(envs.eventKind(each.type)).tone;
    line.append(element("time", "", liveClock(Date.parse(each.time))), element("span", "", sayLine(envs.eventLine(each))));
    return line;
  });
  const CARD_EVENTS = { 1: 0, 2: 1, 3: 3 };
  const fillCard = (card, item, level, now) => {
    const row = item.removed ? wallLive.kept[item.name].row : wallLive.rows.find((each) => each.name === item.name);
    const key = item.removed ? "removed" : envs.bucket(row);
    const q = (selector) => card.querySelector(selector);
    card.dataset.state = key;
    card.dataset.pinned = String(item.pinned);
    setText(q(".wall-card-name"), item.name);
    setText(q(".wall-chip"), item.removed ? say("wallRemoved") : LIVE_CHIPS[key] ? say(LIVE_CHIPS[key]) : "Ready");
    setText(q(".wall-card-who"), [row.nereid, row.owner].filter(Boolean).join(" · "));
    const own = item.removed ? [] : envs.eventsOf(liveFeed(), item.name, 3);
    const headline = item.removed ? null : envs.wallHeadline(row, own, now, liveClock);
    setText(q(".wall-card-hl"), item.removed ? say("wallRemovedSince", { time: liveClock(item.since) }) : sayLine(headline));
    setText(q(".wall-card-small"), headline && headline.small ? sayLine(headline.small) : "");
    const last = item.removed ? null : wallLive.director.last[item.name];
    const tag = q(".wall-card-tag");
    tag.hidden = !last;
    if (last) {
      const found = envs.eventTag(last.kind);
      tag.dataset.tone = found.tone;
      setText(tag.querySelector("b"), say(found.key));
      setText(tag.querySelector("span"), `${sayLine(envs.eventLine(last))} · ${say("wallAgo", { t: envs.duration(Math.max(0, now - last.time) / 1000) })}`);
    }
    const shown = own.slice(0, CARD_EVENTS[level]);
    const eventsKey = [language, ...shown.map((each) => each.id)].join("|");
    const events = q(".wall-card-events");
    if (events.dataset.key !== eventsKey) {
      events.dataset.key = eventsKey;
      events.replaceChildren(...eventLines(shown));
    }
    const pin = q("[data-pin]");
    pin.setAttribute("aria-pressed", String(item.pinned));
    pin.setAttribute("aria-label", say(item.pinned ? "wallUnpin" : "wallPin"));
    const bring = q("[data-bring]");
    bring.hidden = Boolean(item.removed);
    bring.setAttribute("aria-label", say("wallBring"));
  };
  // The fit: a card drops its details one at a time until nothing crosses its inner bottom edge: the event lines, the
  // small line, the who line, the tag, the headline; the name and its chip stay. The absolutely placed controls are left out.
  const FIT_STEPS = 5;
  const overflowing = (card) => {
    const limit = card.clientHeight - parseFloat(window.getComputedStyle(card).paddingBottom);
    return [...card.children].some((child) => child.offsetParent === card && window.getComputedStyle(child).position !== "absolute" && child.offsetTop + child.offsetHeight > limit + 0.5);
  };
  const fitCard = (card) => {
    let step = 0;
    card.dataset.fit = "0";
    while (step < FIT_STEPS && overflowing(card)) {
      step += 1;
      card.dataset.fit = String(step);
    }
  };
  const drawColumn = (main, now) => {
    const list = document.getElementById("wall-column");
    const edge = document.getElementById("wall-edge");
    const c = wallLive.column;
    const d = wallLive.director;
    if (!c) {
      return;
    }
    const shown = envs.wallSubjects(wallLive.rows).map((each) => each.name);
    wallLive.kept = column.keep(wallLive.kept, c.pins, wallLive.rows, now);
    const recent = Object.values(d.last).sort((a, b) => b.time - a.time).map((each) => each.subject);
    const items = main ? column.column({ main, history: d.history, pins: c.pins, shown, recent, kept: wallLive.kept, count: c.count }) : [];
    list.hidden = !items.length;
    edge.hidden = !items.length;
    document.getElementById("wall-count").hidden = !main;
    const level = column.detailLevel(c.width);
    list.style.width = `${c.width}px`;
    list.dataset.level = String(level);
    edge.setAttribute("aria-valuenow", String(c.width));
    const want = new Set(items.map((item) => item.name));
    for (const [name, card] of wallLive.cards) {
      if (!want.has(name)) {
        card.remove();
        wallLive.cards.delete(name);
      }
    }
    const focused = list.contains(document.activeElement) ? document.activeElement : null;
    items.forEach((item, index) => {
      let card = wallLive.cards.get(item.name);
      if (!card) {
        card = newCard(item.name);
        wallLive.cards.set(item.name, card);
      }
      fillCard(card, item, level, now);
      if (list.children[index] !== card) {
        list.insertBefore(card, list.children[index] || null);
      }
    });
    if (focused && document.activeElement !== focused && focused.isConnected) {
      focused.focus({ preventScroll: true });
    }
    for (const card of list.children) {
      fitCard(card);
    }
  };
  // FLIP: before a draw, every panel's box by its subject's name (the main shot under the subject it shows); after it, each
  // one animates from its old box to its new one, divided by the canvas's scale. A new one fades in; one that left is cloned
  // at its old box and falls away. The main shot shrinking into the column and an item growing into it are the same move.
  const boxes = () => {
    const out = new Map();
    const shot = document.getElementById("wall-shot");
    if (!shot.hidden && shot.dataset.subject) {
      out.set(shot.dataset.subject, { box: shot.getBoundingClientRect(), node: shot, main: true });
    }
    for (const card of document.querySelectorAll("#wall-column .wall-card")) {
      out.set(card.dataset.subject, { box: card.getBoundingClientRect(), node: card, main: false });
    }
    return out;
  };
  const flip = (before) => {
    if (wallLive.dragging || reducedMotion() || !before.size) {
      return false;
    }
    const k = canvasScale();
    const after = boxes();
    let shotMoved = false;
    for (const [name, now] of after) {
      const was = before.get(name);
      if (!was) {
        if (!now.main) {
          now.node.animate([{ opacity: 0, transform: "scale(0.97)" }, { opacity: 1, transform: "none" }], { duration: 600, easing: "ease-out" });
        }
        continue;
      }
      const a = now.box;
      const dx = (was.box.left - a.left) / k;
      const dy = (was.box.top - a.top) / k;
      const sx = was.box.width / a.width;
      const sy = was.box.height / a.height;
      if (Math.abs(dx) < 1 && Math.abs(dy) < 1 && Math.abs(sx - 1) < 0.01 && Math.abs(sy - 1) < 0.01) {
        continue;
      }
      shotMoved = shotMoved || now.main;
      now.node.animate([{ transformOrigin: "0 0", transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})` }, { transformOrigin: "0 0", transform: "none" }], { duration: 800, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
    }
    const live = document.getElementById("wall-live");
    const base = live.getBoundingClientRect();
    for (const [name, was] of before) {
      if (after.has(name) || was.main) {
        continue;
      }
      const ghost = was.node.cloneNode(true);
      ghost.classList.add("wall-ghost");
      ghost.removeAttribute("data-subject");
      Object.assign(ghost.style, { left: `${(was.box.left - base.left) / k}px`, top: `${(was.box.top - base.top) / k}px`, width: `${was.box.width / k}px`, height: `${was.box.height / k}px` });
      live.append(ghost);
      ghost.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(160px)" }], { duration: 800, easing: "ease-in", fill: "forwards" }).onfinish = () => ghost.remove();
    }
    return shotMoved;
  };
  const clearColumn = () => {
    for (const card of wallLive.cards.values()) {
      card.remove();
    }
    wallLive.cards.clear();
    for (const ghost of document.querySelectorAll("#wall-live .wall-ghost")) {
      ghost.remove();
    }
    document.getElementById("wall-column").hidden = true;
    document.getElementById("wall-edge").hidden = true;
    document.getElementById("wall-count").hidden = true;
  };
  const drawLive = () => {
    const before = boxes();
    const d = wallLive.director;
    const now = Date.now();
    const found = d.main ? wallLive.rows.find((row) => row.name === d.main) : null;
    const shot = document.getElementById("wall-shot");
    document.getElementById("wall-live-note").hidden = !wallLive.failed;
    shot.hidden = !found;
    document.getElementById("wall-live-none").hidden = Boolean(found) || Boolean(wallLive.rows.length);
    if (!found) {
      const lower = shot.querySelector(".wall-l3");
      if (lower) {
        lower.remove();
      }
      delete shot.dataset.subject;
      clearColumn();
      return;
    }
    const key = envs.bucket(found);
    shot.dataset.state = key;
    shot.dataset.subject = found.name;
    const pinMain = document.getElementById("wall-pin-main");
    pinMain.setAttribute("aria-pressed", String(d.pinMain === found.name));
    pinMain.setAttribute("aria-label", say(d.pinMain === found.name ? "wallUnpinMain" : "wallPinMain"));
    drawColumn(found.name, now);
    const cutNow = wallLive.cuts !== d.cuts;
    wallLive.cuts = d.cuts;
    if (cutNow && !flip(before)) {
      shot.classList.remove("cut");
      void shot.offsetWidth;
      shot.classList.add("cut");
    } else if (!cutNow) {
      flip(before);
    }
    setText(document.getElementById("wall-shot-name"), found.name);
    setText(document.getElementById("wall-shot-chip"), LIVE_CHIPS[key] ? say(LIVE_CHIPS[key]) : "Ready");
    setText(document.getElementById("wall-shot-who"), [found.nereid, found.owner, found.expires ? say("wallExpires", { t: found.expires }) : ""].filter(Boolean).join(" · "));
    const own = envs.eventsOf(liveFeed(), found.name, 50);
    const headline = envs.wallHeadline(found, own, now, liveClock);
    setText(document.getElementById("wall-shot-hl"), sayLine(headline));
    setText(document.getElementById("wall-shot-small"), headline.small ? sayLine(headline.small) : "");
    const numbers = envs.wallStats(found);
    const values = { ready: found.workloads ? numbers.ready : "—", nodes: numbers.nodes, cpu: numbers.cpu, mem: numbers.mem, version: found.version || "—" };
    for (const stat of shot.querySelectorAll("[data-shot-stat]")) {
      setText(stat.querySelector("b"), values[stat.dataset.shotStat]);
      stat.dataset.bad = String(stat.dataset.shotStat === "ready" && found.failing > 0);
    }
    const shownEvents = own.slice(0, 4);
    const eventsKey = [language, found.name, ...shownEvents.map((each) => each.id)].join("|");
    if (eventsKey !== wallLive.eventsKey) {
      wallLive.eventsKey = eventsKey;
      document.getElementById("wall-shot-events").replaceChildren(...eventLines(shownEvents));
    }
    drawLower(shot, found, now);
  };
  // One timer, for the next moment the director may decide something (the end of a hold, of a lower third, of quiet).
  const armDirector = () => {
    window.clearTimeout(wallLive.timer);
    wallLive.timer = null;
    if (wallLive.poll === null) {
      return;
    }
    const next = envs.director.nextAt(wallLive.director, Date.now(), directorCfg());
    if (next !== null) {
      wallLive.timer = window.setTimeout(runDirector, Math.min(Math.max(next - Date.now(), 200), 60000));
    }
  };
  // The feed's events and the ones derived from a state change no event explains (#2940), newest first.
  // Filtered (#2741): only the events of the subjects shown and of the removed ones kept; paused, none newer than the
  // moment the wall was applied.
  const liveFeed = () => {
    const all = [...wallLive.derived, ...wallLive.feed].sort((a, b) => (Date.parse(b.time) || 0) - (Date.parse(a.time) || 0));
    const names = filtering() ? [...wallLive.rows.map((row) => row.name), ...Object.keys(wallLive.kept)] : null;
    const shown = WS.filterEvents(all, names);
    return wallSet.frozen ? shown.filter((each) => (Date.parse(each.time) || 0) <= wallSet.frozen.at) : shown;
  };
  const runDirector = () => {
    // Not before the feed answered once: an arbitrary first shot would hold the shot against what just happened.
    if (wallLive.poll === null || !wallLive.loaded) {
      return;
    }
    wallLive.director = envs.director.direct(wallLive.director, liveFeed(), envs.wallSubjects(wallLive.rows), Date.now(), directorCfg());
    drawLive();
    armDirector();
  };
  const pollLive = async () => {
    if (document.visibilityState !== "visible") {
      return;
    }
    const token = wallLive.token;
    try {
      const answer = await ask(envs.eventsPath());
      if (token !== wallLive.token) {
        return;
      }
      wallLive.feed = Array.isArray(answer.items) ? answer.items : [];
      wallLive.failed = false;
      // The rows reload every 30 s, the events every 5 s: an event not seen before reloads the rows at once, so the
      // shot's chip, headline and numbers change with its lower third, and a new subject is shown with its event (#2871).
      // Live's first answer too: the rows on screen may be 30 s older than the feed (Ready below, Provisioning above).
      const fresh = wallLive.feed.some((each) => each && each.id && !wallLive.ids.has(each.id));
      wallLive.ids = new Set(wallLive.feed.map((each) => each && each.id));
      if (fresh) {
        load();
      }
    } catch (error) {
      if (token !== wallLive.token) {
        return;
      }
      wallLive.failed = true;
    }
    wallLive.loaded = true;
    runDirector();
  };
  // The poll and the timer run only while the wall is shown on Live; leaving stops both and forgets the shot.
  const syncLive = () => {
    const want = wallView.shown && wallView.tab === "live";
    if (want && wallLive.poll === null) {
      wallLive.column = readColumn();
      if (wallLive.column.pinMain) {
        wallLive.director = envs.director.pinMain(wallLive.director, wallLive.column.pinMain, Date.now(), directorCfg());
      }
      wallLive.token += 1;
      wallLive.poll = window.setInterval(pollLive, LIVE_POLL);
      pollLive();
    } else if (!want && wallLive.poll !== null) {
      window.clearInterval(wallLive.poll);
      window.clearTimeout(wallLive.timer);
      wallLive.poll = null;
      wallLive.timer = null;
      wallLive.token += 1;
      wallLive.director = envs.director.initial();
      wallLive.feed = [];
      wallLive.derived = [];
      wallLive.memory = null;
      wallLive.cuts = 0;
      wallLive.failed = false;
      wallLive.loaded = false;
      wallLive.eventsKey = "";
      wallLive.ids = new Set();
      wallLive.kept = {};
      clearColumn();
      const lower = document.querySelector("#wall-shot .wall-l3");
      if (lower) {
        lower.remove();
      }
    }
  };
  document.getElementById("wall-shot").addEventListener("animationend", (event) => {
    if (event.target === event.currentTarget) {
      event.currentTarget.classList.remove("cut");
    }
  });
  document.getElementById("wall-shot-icon").replaceChildren(icons.icon(document, "workspaces"));
  document.getElementById("wall-pin-main").replaceChildren(icons.icon(document, "push-pin"));
  // The column's controls: a pin, bring-to-main, the main shot's pin and the item count, each a button (Enter and Space).
  document.getElementById("wall-live").addEventListener("click", (event) => {
    const button = event.target.closest("[data-pin], [data-bring], [data-pin-main], [data-count]");
    if (!button || !wallLive.column) {
      return;
    }
    const c = wallLive.column;
    const d = wallLive.director;
    const now = Date.now();
    if (button.dataset.pin) {
      c.pins = column.togglePin(c.pins, button.dataset.pin);
      c.count = column.columnCount(c.count, c.pins);
    } else if (button.dataset.bring) {
      c.pins = c.pins.filter((name) => name !== button.dataset.bring);
      wallLive.director = column.bring(d, button.dataset.bring, now, directorCfg());
    } else if (button.dataset.count) {
      c.count = column.columnCount(c.count + Number(button.dataset.count), c.pins);
    } else if (d.main) {
      wallLive.director = column.pinMain(d, d.pinMain === d.main ? null : d.main, now, directorCfg());
      c.pins = c.pins.filter((name) => name !== wallLive.director.pinMain);
    }
    saveColumn();
    drawLive();
    armDirector();
    drawSheet();
  });
  // The column's edge: dragged (no animation while it moves), or by keyboard, 20 px a key; the column is on the right, so
  // left widens it.
  const edge = document.getElementById("wall-edge");
  const setWidth = (px) => {
    wallLive.column.width = column.columnWidth(px);
    drawLive();
  };
  edge.addEventListener("pointerdown", (event) => {
    if (!wallLive.column) {
      return;
    }
    edge.setPointerCapture(event.pointerId);
    wallLive.dragging = { x: event.clientX, width: wallLive.column.width };
  });
  edge.addEventListener("pointermove", (event) => {
    if (wallLive.dragging) {
      setWidth(wallLive.dragging.width + (wallLive.dragging.x - event.clientX) / canvasScale());
    }
  });
  const dropEdge = () => {
    if (wallLive.dragging) {
      wallLive.dragging = null;
      saveColumn();
    }
  };
  edge.addEventListener("pointerup", dropEdge);
  edge.addEventListener("pointercancel", dropEdge);
  edge.addEventListener("keydown", (event) => {
    const step = { ArrowLeft: 20, ArrowRight: -20, Home: -9999, End: 9999 }[event.key];
    if (step === undefined || !wallLive.column) {
      return;
    }
    event.preventDefault();
    wallLive.dragging = { keyboard: true };
    setWidth(wallLive.column.width + step);
    wallLive.dragging = null;
    saveColumn();
  });
  // The wall's Settings sheet (#2741): a translucent side sheet on the left, over the canvas (the wall stays in view,
  // blurred), collapsible to a slim rail; built once and keyed, so an update of the wall keeps its scroll and focus, and
  // its entry animation runs only when it opens. Every change is kept on this device at once and seen on the wall.
  const sheet = document.getElementById("wall-sheet");
  const sheetButton = document.getElementById("wall-settings");
  const seconds = (ms) => `${ms / 1000} s`;
  const SEGMENTS = {
    "wall-updates": { key: "updates", label: (v) => say(v === "live" ? "wallUpdatesLive" : "wallUpdatesRefresh"), text: (v) => (v === "live" ? "wallUpdatesLive" : "wallUpdatesRefresh") },
    "wall-tab-for": { key: "tabFor", label: seconds },
    "wall-hold": { key: "hold", label: seconds },
    "wall-quiet": { key: "quiet", label: (v) => say(v === "rotate" ? "wallQuietRotate" : "wallQuietOldest"), text: (v) => (v === "rotate" ? "wallQuietRotate" : "wallQuietOldest") },
    "wall-quiet-rotate": { key: "quietRotate", label: seconds },
    "wall-items": { key: "count", label: String },
  };
  const SWITCHES = { "wall-rotate-tabs": "rotateTabs", "wall-follow": "follow" };
  const KIND_TEXT = { failed: "wallKindFailed", pressure: "wallKindPressure", ready: "wallKindReady", deleting: "wallKindDeleting", deleted: "wallKindDeleted", requested: "wallKindRequested", step: "wallKindStep", deployment: "wallKindDeployment", recovered: "wallKindRecovered" };
  const iconButton = (name, label, data) => {
    const button = element("button", "icon-button wall-ladder-move");
    button.type = "button";
    button.dataset.label = label;
    button.setAttribute("aria-label", say(label));
    Object.assign(button.dataset, data);
    button.append(icons.icon(document, name));
    return button;
  };
  const buildSheet = () => {
    if (wallSet.built) {
      return;
    }
    wallSet.built = true;
    for (const [id, spec] of Object.entries(SEGMENTS)) {
      const group = document.getElementById(id);
      for (const value of WS.CHOICES[spec.key]) {
        const button = element("button", "", spec.label(value));
        button.type = "button";
        button.dataset.value = String(value);
        if (spec.text) {
          button.dataset.text = spec.text(value);
        }
        group.append(button);
      }
    }
    const ladder = document.getElementById("wall-ladder");
    for (const kind of WS.LADDER) {
      const item = element("li", "wall-ladder-item");
      item.dataset.kind = kind;
      item.draggable = true;
      const grip = element("span", "wall-ladder-grip");
      grip.setAttribute("aria-hidden", "true");
      grip.append(icons.icon(document, "drag-indicator"));
      const name = element("span", "wall-ladder-name", say(KIND_TEXT[kind]));
      name.id = `wall-kind-${kind}`;
      name.dataset.text = KIND_TEXT[kind];
      const toggle = element("button", "wall-switch");
      toggle.type = "button";
      toggle.setAttribute("role", "switch");
      toggle.setAttribute("aria-labelledby", name.id);
      toggle.dataset.may = kind;
      item.append(grip, name, iconButton("arrow-upward", "wallMoveUp", { move: "-1" }), iconButton("arrow-downward", "wallMoveDown", { move: "1" }), toggle);
      ladder.append(item);
    }
    document.getElementById("wall-sheet-close").append(icons.icon(document, "close"));
  };
  const columnCountNow = () => (wallLive.column || readColumn()).count;
  const option = (value, text, chosen) => {
    const found = element("option", "", text);
    found.value = value;
    found.selected = value === chosen;
    return found;
  };
  const fillSelect = (select, items, chosen) => {
    const key = [language, chosen, ...items.map((each) => `${each.id}=${each.name}`)].join("|");
    if (select.dataset.key !== key) {
      select.dataset.key = key;
      select.replaceChildren(option("", say("wallAll"), chosen), ...items.map((each) => option(each.id, each.name, chosen)));
    }
  };
  // Writes the sheet's state into its controls; the ladder's items are moved, never rebuilt, so the focus stays.
  const drawSheet = () => {
    if (!wallSet.built) {
      return;
    }
    const s = wallSet.s;
    for (const [id, spec] of Object.entries(SEGMENTS)) {
      const current = spec.key === "count" ? columnCountNow() : s[spec.key];
      for (const button of document.getElementById(id).children) {
        button.setAttribute("aria-pressed", String(button.dataset.value === String(current)));
      }
    }
    for (const [id, key] of Object.entries(SWITCHES)) {
      document.getElementById(id).setAttribute("aria-checked", String(Boolean(s[key])));
    }
    const menus = WS.menus(wallSet.organizations, wallSet.projects, s);
    fillSelect(document.getElementById("wall-filter-organization"), menus.organizations, s.organization);
    fillSelect(document.getElementById("wall-filter-project"), menus.projects, s.project);
    const ladder = document.getElementById("wall-ladder");
    const items = new Map([...ladder.children].map((each) => [each.dataset.kind, each]));
    s.order.forEach((kind, index) => {
      const item = items.get(kind);
      if (ladder.children[index] !== item) {
        ladder.insertBefore(item, ladder.children[index] || null);
      }
      item.querySelector("[data-move='-1']").disabled = index === 0;
      item.querySelector("[data-move='1']").disabled = index === s.order.length - 1;
      item.querySelector("[data-may]").setAttribute("aria-checked", String(Boolean(s.may[kind])));
    });
    const rail = sheet.dataset.rail === "true";
    const collapse = document.getElementById("wall-sheet-collapse");
    collapse.setAttribute("aria-expanded", String(!rail));
    collapse.dataset.label = rail ? "wallSheetExpand" : "wallSheetCollapse";
    collapse.setAttribute("aria-label", say(collapse.dataset.label));
    collapse.replaceChildren(icons.icon(document, rail ? "chevron-right" : "chevron-left"));
  };
  // The header: the filter's chip, and a paused wall's count of changes with its button to apply them.
  const drawHead = () => {
    const text = WS.chip(wallSet.s, wallSet.organizations, wallSet.projects);
    const chip = document.getElementById("wall-filter-chip");
    chip.hidden = !text;
    setText(chip, text);
    const paused = document.getElementById("wall-paused");
    paused.hidden = !wallSet.frozen;
    setText(document.getElementById("wall-paused-text"), say("wallPaused", { n: wallSet.pending }));
    drawProgress();
  };
  // A filter changed: the main shot is free at once, and nothing the director remembers of the subjects left out stays.
  const freeShot = () => {
    wallLive.director = envs.director.initial();
    wallLive.memory = null;
    wallLive.derived = [];
    wallLive.kept = {};
    wallLive.eventsKey = "";
    if (wallLive.column) {
      wallLive.column.pinMain = null;
      saveColumn();
      clearColumn();
    }
  };
  const applySettings = (next) => {
    const before = wallSet.s;
    if (next === before) {
      return;
    }
    wallSet.s = next;
    try {
      window.localStorage.setItem(WS.KEY, WS.save(next));
    } catch (error) {
      // Storage blocked: the change holds until the page reloads.
    }
    if (before.organization !== next.organization || before.project !== next.project) {
      wallSet.frozen = null;
      freeShot();
    }
    if (before.rotateTabs !== next.rotateTabs || before.tabFor !== next.tabFor) {
      armRotation();
    }
    drawSheet();
    draw();
    armDirector();
  };
  const setCount = (value) => {
    const c = wallLive.column || readColumn();
    c.count = column.columnCount(value, c.pins);
    if (wallLive.column) {
      saveColumn();
      drawLive();
    } else {
      window.localStorage.setItem(COLUMN_KEY, JSON.stringify({ pins: c.pins, width: c.width, count: c.count, pinMain: c.pinMain }));
    }
    drawSheet();
  };
  const openSheet = () => {
    buildSheet();
    wallSet.open = true;
    sheet.hidden = false;
    sheet.classList.add("in");
    sheetButton.setAttribute("aria-expanded", "true");
    drawSheet();
    document.getElementById("wall-sheet-close").focus();
  };
  const closeSheet = (focus = true) => {
    if (!wallSet.open) {
      return;
    }
    wallSet.open = false;
    sheet.hidden = true;
    sheetButton.setAttribute("aria-expanded", "false");
    if (focus) {
      sheetButton.focus();
    }
  };
  sheetButton.append(icons.icon(document, "settings"));
  sheetButton.addEventListener("click", () => (wallSet.open ? closeSheet() : openSheet()));
  sheet.addEventListener("animationend", (event) => {
    if (event.target === sheet) {
      sheet.classList.remove("in");
    }
  });
  document.getElementById("wall-sheet-close").addEventListener("click", () => closeSheet());
  document.getElementById("wall-sheet-collapse").addEventListener("click", () => {
    sheet.dataset.rail = String(sheet.dataset.rail !== "true");
    drawSheet();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && wallSet.open && wallView.shown && !event.defaultPrevented) {
      event.preventDefault();
      closeSheet();
    }
  });
  document.getElementById("wall-apply").addEventListener("click", () => {
    wallSet.frozen = null;
    draw();
  });
  sheet.addEventListener("click", (event) => {
    const segment = event.target.closest(".segmented [data-value]");
    if (segment) {
      const spec = SEGMENTS[segment.parentElement.id];
      const raw = segment.dataset.value;
      const value = /^\d+$/.test(raw) ? Number(raw) : raw;
      if (spec.key === "count") {
        setCount(value);
      } else {
        applySettings(WS.choose(wallSet.s, spec.key, value));
      }
      return;
    }
    const toggle = event.target.closest("[role=switch]");
    if (toggle && SWITCHES[toggle.id]) {
      applySettings(WS.choose(wallSet.s, SWITCHES[toggle.id], !wallSet.s[SWITCHES[toggle.id]]));
    } else if (toggle && toggle.dataset.may) {
      applySettings({ ...wallSet.s, may: { ...wallSet.s.may, [toggle.dataset.may]: !wallSet.s.may[toggle.dataset.may] } });
    } else if (event.target.closest("[data-move]")) {
      const button = event.target.closest("[data-move]");
      applySettings({ ...wallSet.s, order: WS.move(wallSet.s.order, button.closest("[data-kind]").dataset.kind, Number(button.dataset.move)) });
    } else if (event.target.closest("#wall-ladder-reset")) {
      applySettings(WS.reset(wallSet.s));
    }
  });
  for (const key of ["organization", "project"]) {
    document.getElementById(`wall-filter-${key}`).addEventListener("change", (event) => applySettings(WS.choose(wallSet.s, key, event.target.value)));
  }
  // The ladder by drag on a desktop: an item dropped on another takes its place.
  const ladderList = document.getElementById("wall-ladder");
  ladderList.addEventListener("dragstart", (event) => {
    const item = event.target.closest("[data-kind]");
    wallSet.dragging = item ? item.dataset.kind : null;
    if (item && event.dataTransfer) {
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", item.dataset.kind);
    }
  });
  ladderList.addEventListener("dragover", (event) => {
    if (wallSet.dragging) {
      event.preventDefault();
    }
  });
  ladderList.addEventListener("drop", (event) => {
    const target = event.target.closest("[data-kind]");
    if (wallSet.dragging && target) {
      event.preventDefault();
      applySettings({ ...wallSet.s, order: WS.move(wallSet.s.order, wallSet.dragging, { to: wallSet.s.order.indexOf(target.dataset.kind) }) });
    }
    wallSet.dragging = null;
  });
  ladderList.addEventListener("dragend", () => {
    wallSet.dragging = null;
  });
  // The tenancy, read once per opening of the wall, as the person: a refusal leaves the menus empty.
  const loadTenancy = async () => {
    try {
      const [organizations, projects] = await Promise.all([ask("/v1/tenancy/organizations"), ask("/v1/tenancy/projects")]);
      wallSet.organizations = Array.isArray(organizations.items) ? organizations.items : [];
      wallSet.projects = Array.isArray(projects.items) ? projects.items : [];
    } catch (error) {
      wallSet.organizations = [];
      wallSet.projects = [];
    }
    drawSheet();
    if (wallView.shown) {
      draw();
    }
  };
  // The tabs' rotation: Live, Overview, History, each for tabFor, with a thin line under the active tab; a tap on a tab
  // starts its time again.
  const drawProgress = () => {
    const line = document.getElementById("wall-tab-progress");
    const on = wallView.shown && wallSet.s.rotateTabs;
    line.hidden = !on;
    const tab = document.querySelector(`#wall-tabs [data-wall-tab="${wallView.tab}"]`);
    if (on && tab) {
      line.style.left = `${tab.offsetLeft}px`;
      line.style.width = `${tab.offsetWidth}px`;
    }
  };
  const armRotation = () => {
    window.clearTimeout(wallSet.rotation);
    wallSet.rotation = null;
    const line = document.getElementById("wall-tab-progress");
    if (!wallView.shown || !wallSet.s.rotateTabs) {
      line.hidden = true;
      return;
    }
    drawProgress();
    line.style.transition = "none";
    line.style.transform = "scaleX(0)";
    void line.offsetWidth;
    line.style.transition = reducedMotion() ? "none" : `transform ${wallSet.s.tabFor}ms linear`;
    line.style.transform = "scaleX(1)";
    wallSet.rotation = window.setTimeout(() => {
      wallView.tab = WS.nextTab(wallView.tab);
      draw();
      armRotation();
    }, wallSet.s.tabFor);
  };
  const drawWall = (rows) => {
    if (!wallView.shown) {
      return;
    }
    drawFull();
    for (const tab of document.querySelectorAll("#wall-tabs [data-wall-tab]")) {
      tab.setAttribute("aria-selected", String(tab.dataset.wallTab === wallView.tab));
    }
    drawHead();
    const overview = wallView.tab === "overview";
    const onLive = wallView.tab === "live";
    document.getElementById("wall-overview").hidden = !overview;
    document.getElementById("wall-live").hidden = !onLive;
    const soon = document.getElementById("wall-soon");
    soon.hidden = overview || onLive;
    soon.textContent = overview || onLive ? "" : say("wallHistorySoon");
    wallLive.rows = rows;
    // #2940: each reading of the health is one reading of the subjects' states; a change no event explains is news.
    if (state.reading !== wallLive.reading && !wallSet.frozen) {
      wallLive.reading = state.reading;
      const found = envs.director.derive(wallLive.memory, envs.wallSubjects(rows), wallLive.feed, Date.now(), directorCfg());
      wallLive.memory = found.memory;
      wallLive.derived = [...found.events, ...wallLive.derived].slice(0, 50);
    }
    syncLive();
    if (onLive) {
      runDirector();
    }
    const numbers = envs.wallNumbers(rows);
    for (const cell of document.querySelectorAll("#wall-numbers [data-number]")) {
      const value = numbers[cell.dataset.number];
      cell.querySelector("b").textContent = value === null ? "—" : String(value);
      cell.dataset.tone = value ? NUMBER_TONES[cell.dataset.number] || "" : "";
    }
    const { tiles, more } = envs.wallTiles(rows);
    const grid = envs.wallGrid(tiles.length);
    const list = document.getElementById("wall-tiles");
    list.dataset.cols = String(grid.cols);
    list.dataset.rows = String(grid.rows);
    list.dataset.size = grid.size;
    list.replaceChildren(...tiles.map((row) => wallTile(row, grid.size)));
    const extra = document.getElementById("wall-more");
    extra.hidden = !more;
    extra.textContent = more ? say("wallMore", { n: more }) : "";
  };
  // The canvas keeps its 1600 x 900 and is scaled, centred, to the window: a TV and a laptop show the same wall.
  const scaleWall = () => {
    if (!wallView.shown) {
      return;
    }
    const scale = Math.min(window.innerWidth / 1600, window.innerHeight / 900);
    const left = (window.innerWidth - 1600 * scale) / 2;
    const top = (window.innerHeight - 900 * scale) / 2;
    wallCanvas.style.transform = `translate(${left}px, ${top}px) scale(${scale})`;
  };
  const tick = () => {
    document.getElementById("wall-clock").textContent = new Date().toLocaleTimeString(language, { ...hours(), hour: "2-digit", minute: "2-digit", second: "2-digit" });
    if (wallLive.poll !== null) {
      drawLive();
    }
  };
  // The full-screen button: the wall's frame in full screen; leaving it by Esc updates the button too.
  const drawFull = () => {
    const full = document.fullscreenElement === wallRoot;
    wallFull.setAttribute("aria-pressed", String(full));
    document.getElementById("wall-full-switch").setAttribute("aria-checked", String(full));
    wallFull.setAttribute("aria-label", say(full ? "wallFullExit" : "wallFull"));
    wallFull.replaceChildren(icons.icon(document, full ? "fullscreen-exit" : "fullscreen"));
  };
  const toggleFull = () => {
    const asked = document.fullscreenElement ? document.exitFullscreen() : wallRoot.requestFullscreen();
    Promise.resolve(asked).catch((error) => console.warn("full screen was refused:", error));
  };
  wallFull.addEventListener("click", toggleFull);
  document.getElementById("wall-full-switch").addEventListener("click", toggleFull);
  document.addEventListener("fullscreenchange", drawFull);
  for (const tab of document.querySelectorAll("#wall-tabs [data-wall-tab]")) {
    tab.addEventListener("click", () => {
      wallView.tab = tab.dataset.wallTab;
      draw();
      armRotation();
    });
  }
  window.addEventListener("resize", scaleWall);
  document.getElementById("env-wall-open").append(icons.icon(document, "tv"));
  // The way out (#3258): the close control and Esc go back to the screen the wall was opened from, the last route of the
  // portal that was not the wall's, or the list when the wall was the first screen. In full screen Esc leaves full screen
  // first (the browser's own, or here when the key reaches the page); a dialog, a menu or the settings take their Esc first.
  // Opened from a screen of the portal, the close goes back in the history to that screen's own entry, so the browser's
  // Back never opens the wall again; a wall that was the first screen is replaced by the list, leaving no entry under it.
  let wallFrom = envs.wallRoute(window.location.hash) ? null : window.location.hash;
  let wallBack = false;
  window.addEventListener("hashchange", (event) => {
    if (!envs.wallRoute(window.location.hash)) {
      wallFrom = window.location.hash;
      wallBack = false;
    } else if (!envs.wallRoute(new URL(event.oldURL).hash)) {
      wallBack = true;
    }
  });
  const closeWall = () => {
    if (wallBack && wallFrom) {
      window.history.back();
      return;
    }
    window.location.replace(wallFrom || "#/environments");
  };
  const wallClose = document.getElementById("wall-close");
  wallClose.append(icons.icon(document, "close"));
  wallClose.addEventListener("click", closeWall);
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !wallView.shown || event.defaultPrevented || wallSet.open) {
      return;
    }
    if (document.querySelector("dialog[open], [role=menu]:not([hidden])")) {
      return;
    }
    event.preventDefault();
    if (document.fullscreenElement) {
      document.exitFullscreen().catch(() => {});
      return;
    }
    closeWall();
  });
  // Shows or hides the wall; leaving it leaves full screen and stops the clock.
  const showWall = (on) => {
    if (on === wallView.shown) {
      return;
    }
    wallView.shown = on;
    wallRoot.hidden = !on;
    window.clearInterval(wallView.clock);
    wallView.clock = null;
    syncLive();
    armRotation();
    if (on) {
      tick();
      wallView.clock = window.setInterval(tick, 1000);
      drawFull();
      scaleWall();
      loadTenancy();
    } else {
      closeSheet(false);
      if (document.fullscreenElement === wallRoot) {
        document.exitFullscreen().catch(() => {});
      }
    }
  };

  // Loading in place (#2946): before the first answer the Split is drawn at once on the skeleton's answers
  // (environments.js, placeholder), under the kit's data-loading, so every box is at its final size: the list's rows and,
  // side by side or with the route's Environment, the item's header and cards. The placeholders are out of a screen
  // reader's way and cannot be chosen. The first answer is drawn under the skeleton, then the attribute goes and the
  // arrival plays; a refresh of a list that shows data never brings it back.
  const splitRoot = document.getElementById("env-split");
  const HELD = ["env-chips", "env-rows", "env-one"];
  const hold = (on) => {
    for (const id of HELD) {
      const part = document.getElementById(id);
      part.toggleAttribute("inert", on);
      if (on) {
        part.setAttribute("aria-hidden", "true");
      } else {
        part.removeAttribute("aria-hidden");
      }
    }
  };
  const drawSkeleton = () => {
    const found = envs.placeholder(state.name || undefined);
    const real = { environments: state.environments, workloads: state.workloads, healths: state.healths, versions: state.versions, cpu: state.cpu, shown: state.shown };
    split.loading(splitRoot, true);
    hold(true);
    Object.assign(state, found, { cpu: null, placeholder: true });
    try {
      const rows = envs.environmentRows(found.environments, found.workloads, Date.now(), found.healths, found.versions);
      state.shown = state.name || frame.first() ? rows[0].name : null;
      frame.set({ chosen: Boolean(state.shown) });
      drawList(rows);
      mark(state.shown);
      drawOne(rows, state.shown);
    } finally {
      Object.assign(state, real, { placeholder: false });
    }
  };

  const draw = () => {
    if (!state.environments && !state.error) {
      drawWall(wallView.shown ? wallRows([]) : []);
      drawSkeleton();
      return;
    }
    // The list holds the active Project's Environments only (#3292): every one for "All Projects". The Environment the
    // route names is found among all of them (a link, a bookmark, Back): it opens, and the list stays filtered.
    const rowsOf = (found, scoped = true) => {
      const all = found.environments ? found.environments : [];
      return envs.environmentRows(scoped ? inActiveProject(all) : all, found.workloads, Date.now(), state.healths, state.versions);
    };
    const rows = rowsOf(state);
    drawWall(wallView.shown ? wallRows(rows) : rows);
    // A narrow frame shows the list or the route's Environment; a wide one the list and the one chosen beside it (#2945).
    const before = state.shown;
    state.shown = pick(rows);
    frame.set({ chosen: Boolean(state.shown) });
    // Manual keeps the answers on screen and counts what a tap would change; the health and the numbers inside a row
    // still move, as they are no change (#2737).
    if (listView.manual && !listView.frozen && state.environments) {
      listView.frozen = { environments: state.environments, workloads: state.workloads };
    }
    const held = listView.manual && listView.frozen ? rowsOf(listView.frozen) : null;
    drawList(held || rows, held ? envs.changes(held, rows) : 0);
    mark(state.shown);
    drawOne(rowsOf(state, false), state.shown);
    // The first answer was drawn under the skeleton: the arrival (#2946). Later, a choice settles the item with a short fade.
    const arrived = splitRoot.hasAttribute("data-loading");
    hold(false);
    split.loading(splitRoot, false);
    if (!arrived && state.shown && state.shown !== before) {
      split.settle(document.getElementById("env-one"));
    }
  };

  const ask = async (path) => {
    const response = await session.api.get(path);
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw refused(response, body, `${path}: ${response.status}`);
    }
    return body;
  };

  // The first answer of the Environments and the Workloads, served or not (the menu's count waits for it, never for the
  // signals asked after it).
  let firstAnswer = () => {};
  const answered = new Promise((resolve) => { firstAnswer = resolve; });

  const load = async () => {
    if (state.loading) {
      return;
    }
    state.loading = true;
    state.deployersFor = null;
    draw();
    try {
      const [environments, workloads] = await Promise.all([ask("/v1/environment/environments"), ask("/v1/environment/workloads")]);
      // An answer asked before a write of this screen may predate it: dropped, never drawn over the object the write
      // answered (#3538); the list is read again below. The first answer is always kept: there is nothing to keep yet.
      if (!state.again || !state.environments) {
        state.environments = Array.isArray(environments.items) ? environments.items : [];
        state.workloads = Array.isArray(workloads.items) ? workloads.items : [];
        state.error = null;
        state.missing = false;
        state.ended = false;
        state.checked = new Date();
      }
    } catch (error) {
      // A read from before a write that fails is dropped too: the read asked again decides (#3538).
      if (!state.again || !state.environments) {
        state.error = String((error && error.message) || error);
        state.missing = error && error.code === "ReefMissing";
        state.ended = Boolean(error && error.code === SIGNIN_ENDED);
      }
    } finally {
      state.loading = false;
      // The signals are asked next: what is shown waits for them in place (#2946).
      state.signalling = !state.error;
      draw();
      firstAnswer();
    }
    // The Projects the person may see, for the Serves card's NAMEs (#3291), never holding the rows: refused or failed, the
    // card names each Project by its id.
    if (!state.error) {
      ask("/v1/tenancy/projects").then((answer) => {
        state.projects = Array.isArray(answer && answer.items) ? answer.items : [];
      }, () => {
        state.projects = state.projects || [];
      }).then(draw);
    }
    // A write of this screen (#3200) asked again while this answer was on its way: it may predate the write.
    if (state.again) {
      state.again = false;
      load();
      return;
    }
    // The sparklines and the health after the rows, never holding them: a failure leaves the rows without them. The
    // list asks each Environment's health at once (#2306: its queries are the Environment's own namespaces); a phone
    // showing one Environment asks for that one only.
    const shown = state.shown;
    if (state.error) {
      return;
    }
    if (shown && !wide()) {
      const answer = await ask(envs.signalsPath(shown)).catch(() => null);
      state.signalling = false;
      if (state.shown === shown) {
        state.cpu = answer && answer.workloads && typeof answer.workloads === "object" ? answer.workloads : null;
        state.healths = { ...state.healths, [shown]: answer ? answer.health : null };
        state.reading = (state.reading || 0) + 1;
        state.versions = { ...state.versions, [shown]: answer ? answer.kubernetes : null };
      }
      draw();
      return;
    }
    const names = (state.environments || []).map((item) => item && item.metadata && item.metadata.name).filter(Boolean);
    const answers = await Promise.all(names.map((name) => ask(envs.signalsPath(name)).catch(() => null)));
    state.signalling = false;
    if (state.shown === shown || !shown) {
      state.healths = Object.fromEntries(names.map((name, index) => [name, answers[index] ? answers[index].health : null]));
      state.reading = (state.reading || 0) + 1;
      state.versions = Object.fromEntries(names.map((name, index) => [name, answers[index] ? answers[index].kubernetes : null]));
      const own = answers[names.indexOf(state.shown)];
      state.cpu = own && own.workloads && typeof own.workloads === "object" ? own.workloads : null;
    }
    draw();
  };

  const visible = () => document.visibilityState === "visible" && !document.getElementById("environments").hidden;
  document.getElementById("env-refresh").append(icons.icon(document, "refresh"));
  document.getElementById("env-refresh").addEventListener("click", load);
  document.getElementById("env-retry").addEventListener("click", retried(document.getElementById("env-error"), session, load));
  document.querySelector("#env-empty .empty-icon").append(icons.icon(document, "workspaces"));
  document.getElementById("env-icon").append(icons.icon(document, "workspaces"));
  document.getElementById("env-nothing-icon").append(icons.icon(document, "workspaces"));
  document.getElementById("env-find-icon").append(icons.icon(document, "search"));
  document.getElementById("env-widen").append(icons.icon(document, "fullscreen"), icons.icon(document, "fullscreen-exit"));
  document.getElementById("env-close").append(icons.icon(document, "close"));
  // A narrow frame showing the route's Environment: the shell's back arrow returns to the list (#2945).
  document.getElementById("app-back").addEventListener("click", () => {
    if (coreBack() && !document.getElementById("environments").hidden) {
      window.location.hash = envs.envHash(null);
    }
  });
  // A click on the chosen row leaves nothing chosen; on another row, its link chooses it.
  listRoot.addEventListener("click", (event) => {
    const link = event.target.closest("a.nk-pane-row");
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    if (link.getAttribute("aria-current") === "true") {
      event.preventDefault();
      leave();
    }
  });
  // Live or Manual updates (#2874), from the status bar's Live chip (#3153): the kit's menu, the mode in use checked.
  const liveChip = document.getElementById("shell-live");
  liveChip.addEventListener("click", async () => {
    if (liveChip.disabled || document.getElementById("environments").hidden) {
      return;
    }
    const kit = await import("/actions.js");
    const picked = await kit.menu(liveChip, [[
      { id: "live", label: say("modeLive"), checked: !listView.manual },
      { id: "manual", label: say("modeManual"), checked: listView.manual },
    ]]);
    if (!picked || (picked === "manual") === listView.manual) {
      return;
    }
    listView.manual = picked === "manual";
    listView.frozen = listView.manual ? { environments: state.environments, workloads: state.workloads } : null;
    try {
      storage().setItem(UPDATES, listView.manual ? "manual" : "live");
    } catch {
      // A browser that keeps nothing still switches, for this visit.
    }
    draw();
  });
  const pendingButton = document.getElementById("env-pending");
  pendingButton.prepend(icons.icon(document, "refresh"));
  pendingButton.addEventListener("click", () => {
    listView.frozen = { environments: state.environments, workloads: state.workloads };
    draw();
  });
  for (const chip of document.querySelectorAll("#env-chips [data-filter]")) {
    chip.addEventListener("click", () => {
      listView.filter = chip.dataset.filter;
      draw();
    });
  }
  // The filter by name, always there: it filters on every keystroke, Escape empties it, and leaving the destination too.
  const find = document.getElementById("env-find");
  const unfiltered = () => {
    if (listView.search) {
      find.value = "";
      listView.search = "";
      draw();
    }
  };
  find.addEventListener("input", () => {
    listView.search = find.value;
    draw();
  });
  find.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && find.value) {
      event.preventDefault();
      unfiltered();
    }
  });
  searchClears.set("environments", [unfiltered]);
  redrawPlaces = draw;
  window.setInterval(() => visible() && liveUpdates() && load(), 30000);
  document.addEventListener("visibilitychange", () => {
    if (visible() && liveUpdates() && (!state.checked || Date.now() - state.checked.getTime() > 30000)) {
      load();
    }
  });
  return {
    load,
    // The Environments read so far, as the list's rows (#2953: the top bar's search finds one by name); none before the first answer.
    // Every one, whatever the active Project (#3292): the search reaches an Environment outside it, which then opens.
    rows: () => (state.environments ? envs.environmentRows(state.environments, state.workloads, Date.now(), state.healths, state.versions) : []),
    // New environment with a Project chosen (#3259): the Organizations' Project detail opens it.
    newEnvironment: (project, anchor) => create(anchor, project),
    // The active Project changed (#3292): the list draws again from the answers it holds.
    rescope() {
      if (state.environments || state.error) {
        draw();
      }
    },
    // Opens the list (name null) or one Environment beside it; the list keeps its filter. Loads when nothing was read
    // yet or the last answer is older than the refresh.
    open(name) {
      const moved = name !== state.name;
      const asks = moved || !state.checked || Date.now() - state.checked.getTime() > 30000;
      if (moved) {
        state.cpu = null;
      }
      if (name) {
        state.closed = false;
      }
      state.name = name;
      // The answers are asked next: an Environment with no signals yet waits for them in place (#2946).
      state.signalling = state.signalling || (asks && Boolean(state.environments));
      draw();
      if (moved || !state.checked || Date.now() - state.checked.getTime() > 30000) {
        load();
      }
    },
    // Opens the wall (#2738) over the list, or closes it; loads when the last answer is older than the refresh.
    wall(on) {
      showWall(on);
      if (!on) {
        return;
      }
      if (state.name) {
        unfiltered();
        state.name = null;
      }
      draw();
      if (!state.checked || Date.now() - state.checked.getTime() > 30000) {
        load();
      }
    },
    // Whether the destination shows: once the API answered the Environments (an older API, a reef not installed or a
    // failure keeps it out of the bar; ReefMissing hides it again).
    served: () => state.environments !== null && !state.missing,
    // Settles once the first answer came (above), before the signals.
    answered,
    // The destination chosen from the menu: side by side, the list opens with its first item chosen again.
    fresh() {
      state.closed = false;
    },
  };
}

// A Nereid's own screen (#2176, spec 0013's Detail): a tap on a row or a card with a Nereid opens it at
// #/nereids/<reef>/<nereid>/<range>, so a reload or a shared link reopens it. Its header (the row's icon, the reef, the
// Nereid, the state and reason of the home's last rows), the range as a segmented button, the four RED signals with
// their charts, the pods' CPU and memory against their limits, the restarts, one line per pod and what waits for
// another issue; "Live" and the time of the answer in the bottom bar, away from the front camera. Asked again every
// step of the range (status.js, step) while it is visible, and on a range change; nothing runs once it is left.
function chartOf(home, series, className) {
  const found = home.chart(series, 100, 40);
  if (!found) {
    return null;
  }
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", className);
  svg.setAttribute("viewBox", "0 0 100 40");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  // The arrival (#2946): the area grows from its base and the line draws itself (kit.css's .nk-grow and .nk-draw).
  for (const [name, d] of [["chart-area nk-grow", found.area], ["chart-line nk-draw", found.line]]) {
    if (d) {
      const path = document.createElementNS(SVG_NS, "path");
      path.setAttribute("class", name);
      path.setAttribute("d", d);
      if (name.includes("nk-draw")) {
        path.setAttribute("pathLength", "1");
      }
      svg.append(path);
    }
  }
  return svg;
}

// The desktop's charts (#1815, slice 1): from 1280 px the detail's cards draw Apache ECharts line charts, with axes, a
// tooltip and an animated change of range; below it, or when the library fails to load, the SVG charts of chartOf. The
// library loads only on a desktop, as a script of the portal's own origin, so the CSP stays as it is and a phone never
// downloads it. It is the official simple build (line, bar, pie, the grid), which has no tooltip component: the tooltip
// is the portal's own element, placed through the chart's pixel conversions.
const DESKTOP = window.matchMedia("(min-width: 1280px)");
const ECHARTS = "/vendor/echarts-6.1.0.simple.min.js";
let echartsLoading = null;

function echartsLoaded() {
  if (!echartsLoading) {
    echartsLoading = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = ECHARTS;
      script.async = true;
      script.addEventListener("load", () => (window.echarts ? resolve(window.echarts) : reject(new Error(`${ECHARTS}: no echarts`))));
      script.addEventListener("error", () => reject(new Error(`${ECHARTS}: not loaded`)));
      document.head.append(script);
    });
  }
  return echartsLoading;
}

// The desktop charts of one screen, by card key: each keeps its element and its ECharts instance across draws, so a new
// answer (a range changed, the next step) moves the line instead of drawing it anew.
function desktopCharts(home) {
  const charts = new Map();
  const state = { lib: null, failed: false, asking: false };

  // The point lifted under the pointer: a line with no symbols draws it for the moment, and only a downplay of that
  // same point takes it away.
  const lift = (entry, index) => {
    if (entry.lifted !== null) {
      entry.chart.dispatchAction({ type: "downplay", seriesIndex: 0, dataIndex: entry.lifted });
    }
    entry.lifted = index;
    if (index !== null) {
      entry.chart.dispatchAction({ type: "highlight", seriesIndex: 0, dataIndex: index });
    }
  };

  const hide = (entry) => {
    entry.tip.hidden = true;
    lift(entry, null);
  };

  // The tooltip: the point nearest the pointer in time, its time and value in the card's format, above the point.
  const pointed = (entry, event) => {
    const at = [event.offsetX, event.offsetY];
    if (!entry.data || !entry.chart.containPixel({ gridIndex: 0 }, at)) {
      hide(entry);
      return;
    }
    const [time] = entry.chart.convertFromPixel({ gridIndex: 0 }, at);
    let index = 0;
    entry.data.forEach(([each], i) => {
      if (Math.abs(each - time) < Math.abs(entry.data[index][0] - time)) {
        index = i;
      }
    });
    const [when, value] = entry.data[index];
    const [x, y] = entry.chart.convertToPixel({ gridIndex: 0 }, [when, value ?? 0]);
    const [timeText, valueText] = entry.tip.children;
    timeText.textContent = new Date(when).toLocaleString(language, entry.wide
      ? { ...hours(), weekday: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }
      : { ...hours(), hour: "2-digit", minute: "2-digit", second: "2-digit" });
    valueText.textContent = value === null ? say("noData") : entry.format(value, language);
    entry.tip.style.left = `${x}px`;
    entry.tip.style.top = `${y}px`;
    entry.tip.dataset.side = x > entry.host.clientWidth / 2 ? "left" : "right";
    entry.tip.hidden = false;
    lift(entry, value === null ? null : index);
  };

  const dispose = () => {
    for (const entry of charts.values()) {
      entry.watch.disconnect();
      entry.chart.dispose();
    }
    charts.clear();
  };

  // Whether the cards draw ECharts now; on a desktop the first ask loads the library and redraws once it is there.
  const ready = (redraw) => {
    if (!DESKTOP.matches || state.failed) {
      return false;
    }
    if (!state.lib && !state.asking) {
      state.asking = true;
      echartsLoaded()
        .then((lib) => { state.lib = lib; })
        .catch(() => { state.failed = true; })
        .finally(() => { state.asking = false; redraw(); });
    }
    return Boolean(state.lib);
  };

  // A card's plot: its element, kept across draws (the chart is made once the card is in the page, in paint).
  const plot = (key) => {
    if (!charts.has(key)) {
      const box = element("div", "detail-plot");
      const host = element("div", "detail-echart");
      host.setAttribute("aria-hidden", "true");
      const tip = element("div", "detail-tip");
      tip.hidden = true;
      tip.append(element("span", "detail-tip-time"), element("span", "detail-tip-value"));
      box.append(host, tip);
      charts.set(key, { box, host, tip, chart: null, watch: null, series: null, colours: null, data: null, lifted: null });
    }
    return charts.get(key).box;
  };

  // Draws each card's series in its chart, in the colours of the card's tokens (its state, the errors' red above zero)
  // read from the page, so both schemes are right; a card no longer drawn loses its chart.
  const paint = (drawn) => {
    for (const [key, entry] of charts) {
      if (!drawn.some((each) => each.key === key)) {
        entry.watch?.disconnect();
        entry.chart?.dispose();
        charts.delete(key);
      }
    }
    for (const { key, card, series } of drawn) {
      const entry = charts.get(key);
      const css = getComputedStyle(card);
      const token = (name) => css.getPropertyValue(name).trim();
      const colours = [token("--chart"), token("--nereus-on-surface-variant"), token("--nereus-outline-variant"), token("--nereus-font")];
      if (!entry.chart) {
        entry.chart = state.lib.init(entry.host, null, { renderer: "canvas" });
        entry.chart.getZr().on("mousemove", (event) => pointed(entry, event));
        entry.chart.getZr().on("globalout", () => hide(entry));
        entry.watch = new ResizeObserver(() => entry.chart.resize());
        entry.watch.observe(entry.host);
      }
      if (entry.series === series && entry.colours.join() === colours.join()) {
        continue;
      }
      const [colour, muted, line, font] = colours;
      entry.series = series;
      entry.colours = colours;
      entry.data = home.plotted(series);
      entry.format = home.FORMATS[key];
      entry.wide = entry.data.length > 1 && entry.data[entry.data.length - 1][0] - entry.data[0][0] > 2 * 86400 * 1000;
      hide(entry);
      const wide = entry.wide;
      entry.chart.setOption({
        animationDuration: 500,
        animationDurationUpdate: 600,
        animationEasingUpdate: "cubicInOut",
        textStyle: { fontFamily: font },
        grid: { left: 4, right: 12, top: 10, bottom: 4 },
        xAxis: {
          type: "time",
          axisLine: { lineStyle: { color: line } },
          axisTick: { show: false },
          splitLine: { show: false },
          axisLabel: {
            color: muted,
            hideOverlap: true,
            formatter: (time) => new Date(time).toLocaleString(language, wide ? { day: "numeric", month: "short" } : { ...hours(), hour: "2-digit", minute: "2-digit" }),
          },
        },
        yAxis: {
          type: "value",
          min: 0,
          splitNumber: 3,
          axisLabel: { color: muted, formatter: (value) => (value === 0 ? "0" : entry.format(value, language)) },
          splitLine: { lineStyle: { color: line } },
        },
        series: [{
          type: "line",
          data: entry.data,
          showSymbol: false,
          symbolSize: 7,
          connectNulls: false,
          lineStyle: { color: colour, width: 1.6 },
          itemStyle: { color: colour },
          areaStyle: { color: colour, opacity: 0.14 },
        }],
      });
    }
  };

  return { ready, plot, paint, dispose, state };
}

const SIGNAL_TEXTS = {
  rate: ["signalRate", "hintRate"],
  errors: ["signalErrors", "hintErrors"],
  duration: ["signalDuration", "hintDuration"],
  saturation: ["signalSaturation", "hintSaturation"],
};
// The Nereus API (#2195) answers requests, not reconcile passes: its rate and errors say so. Its row names the Nereid of
// the core, core (#2437).
const REQUEST_HINTS = { rate: "hintRequests", errors: "hintRequestErrors" };
const API_ROW = { reef: "core", nereid: "core" };

// The same screen shows one Workload (#2305, spec 0014's One Workload): its route is {environment, workload, range}
// (environments.js, workloadRoute), its answer GET /v1/environment/environments/<name>/workloads/<workload>; its head
// is the Workload, its version and phase, the RED cards say "no route at the edge" until #2308, Saturation is its CPU
// of its limit, and no VPA recommendation is shown. A Nereid's numbers are the item of Status's Split (#2947); a
// Workload's take the whole width of the Environments: the pane moves to its own frame (#workload) while it shows.
function nereidScreen(session, icons, home, envs, split, frame) {
  const section = document.getElementById("nereid");
  // A Workload's frame is never wired as a Split, but the kit's rules read its widths (#3046).
  split.measure(document.getElementById("workload-split"));
  const state = { route: null, answer: null, health: null, error: null, absent: false, loading: false, checked: 0, timer: null, asked: 0, fromHome: false, placeholder: false };
  const visible = () => document.visibilityState === "visible" && !section.hidden && state.route !== null;
  const desktop = desktopCharts(home);
  const isWorkload = (route) => Boolean(route && route.workload);
  const routeKey = (route) => (isWorkload(route) ? `w/${route.environment}/${route.workload}` : `n/${route.reef}/${route.nereid}`);
  const pathOf = (route) => (isWorkload(route) ? envs.workloadPath(route) : home.detailPath(route));
  const hashOf = (route) => (isWorkload(route) ? envs.workloadHash(route) : home.routeHash(route));
  const statusSplit = document.getElementById("status-split");
  const nothing = document.getElementById("status-nothing");
  // The skeleton's Nereid (#2946): the first row of the skeleton's answer, at the default range.
  const PLACEHOLDER = home.placeholder().items[0];

  // A card: its label and hint, the value (or "no data"), which counts up as it arrives (#2946), short notes under it,
  // one per line, the chart of its series. notes: [[text, missing]...], a missing one in the no-data style. On a desktop
  // (#1815) the chart is an ECharts one, drawn once the card is in the page: plotted collects it.
  const card = (key, label, hint, value, series, failing, plotted, notes = []) => {
    const box = element("div", "detail-card");
    const head = element("div", "detail-card-head");
    head.append(element("span", "detail-label nk-skeleton", label));
    if (hint) {
      head.append(element("span", "detail-hint nk-skeleton", hint));
    }
    const shown = element("span", "detail-value nk-skeleton", value ?? say("noData"));
    shown.toggleAttribute("data-missing", value === null);
    shown.toggleAttribute("data-failing", Boolean(failing));
    shown.toggleAttribute("data-count-up", value !== null);
    box.toggleAttribute("data-failing", Boolean(failing));
    box.append(head, shown);
    for (const [text, missing] of notes) {
      const note = element("span", "detail-note nk-skeleton", text);
      note.toggleAttribute("data-missing", Boolean(missing));
      box.append(note);
    }
    box.dataset.key = key;
    if (value !== null && plotted && home.plotted(series)) {
      box.append(desktop.plot(key));
      plotted.push({ key, card: box, series });
      return box;
    }
    const drawn = value === null ? null : chartOf(home, series, "detail-chart");
    if (drawn) {
      box.append(drawn);
    }
    return box;
  };

  // A meter of a resource against its limit, with its legend; "no limit" without one.
  const meterOf = (label, resource) => {
    const box = element("div", "detail-meter");
    const legend = element("div", "meter-legend");
    legend.append(
      element("span", "meter-label nk-skeleton", label),
      element("span", "meter-text nk-skeleton", resource.meter ? say("ofLimit", { v: resource.value, limit: resource.limit }) : resource.value === null ? say("noData") : say("noLimit")),
    );
    box.append(legend);
    if (resource.meter) {
      const bar = element("div", "meter");
      bar.setAttribute("role", "meter");
      bar.setAttribute("aria-label", label);
      bar.setAttribute("aria-valuemin", "0");
      bar.setAttribute("aria-valuemax", "100");
      bar.setAttribute("aria-valuenow", String(Math.round(resource.meter.ratio * 100)));
      bar.dataset.level = resource.meter.level;
      const fill = element("span", "meter-fill");
      fill.style.width = `${resource.meter.ratio * 100}%`;
      bar.append(fill);
      box.append(bar);
    }
    return box;
  };

  // A pair of the kit's .nk-pairs: a label at the left, its value at the right, in the bad or the no-data style.
  const pair = (label, value, className) => [element("dt", "", label), element("dd", className || "", value)];

  const pod = (item) => {
    const li = element("li", "pod");
    const name = element("span", "pod-name nk-skeleton", item.pod);
    name.title = item.name;
    const meta = element("span", "pod-meta nk-skeleton");
    const parts = [item.node, item.age === "-" ? null : item.age, item.restarts === null ? null : counted("restarts", item.restarts)].filter(Boolean);
    meta.textContent = parts.join(" · ");
    if (item.reason) {
      const reason = element("span", "pod-reason", item.reason);
      reason.toggleAttribute("data-oom", item.oom);
      meta.append(parts.length ? " · " : "", reason);
    }
    li.append(name, meta);
    return li;
  };

  // A Reef's group of kinds (#2417, Material 3's expandable list): the Reef and how many kinds it has, closed by default so
  // the signals stay first on a phone; opened, one line per kind, its resource under it and its count of objects at the
  // end, no number when the API has none (never 0).
  const kindGroup = (reef) => {
    const group = element("details", "kind-group");
    group.dataset.reef = reef.name;
    const summary = element("summary", "kind-summary");
    const text = element("span", "kind-summary-text");
    const supporting = reef.kinds === null ? say("kindsUnknown") : reef.kinds.length ? counted("kinds", reef.kinds.length) : say("noKinds");
    text.append(element("span", "kind-reef", reef.name), element("span", "nk-supporting", supporting));
    const chevron = element("span", "kind-chevron");
    chevron.append(icons.icon(document, "expand-more"));
    summary.append(text, chevron);
    const list = element("ul", "kind-list");
    list.append(...(reef.kinds || []).map((kind) => {
      const li = element("li", "kind");
      const name = element("span", "kind-text");
      name.append(element("span", "kind-name", kind.kind), element("span", "kind-resource", kind.resource));
      li.append(name);
      if (kind.shown !== null) {
        const count = element("span", "kind-count", kind.shown);
        count.title = `${kind.shown} ${say("objects")}`;
        li.append(count);
      }
      return li;
    }));
    group.append(summary, list);
    return group;
  };

  // Redraws keep each group open or closed as the person left it.
  const drawKinds = (found) => {
    const holder = document.getElementById("detail-kinds");
    const reefs = found ? found.reefs : [];
    holder.hidden = !reefs.length;
    const groups = document.getElementById("detail-kind-groups");
    const open = new Set([...groups.querySelectorAll("details[open]")].map((each) => each.dataset.reef));
    groups.replaceChildren(...reefs.map((reef) => {
      const group = kindGroup(reef);
      group.open = open.has(reef.name);
      return group;
    }));
  };

  // The facts of the item's header, label over value, before the range at their right.
  const FACT_WORDS = { reef: "factReef", version: "detailVersion", rate: "signalRate", errors: "signalErrors", p95: "factP95", environment: "factEnvironment" };
  const drawFacts = (facts) => {
    const line = document.getElementById("detail-facts");
    const end = line.querySelector(".nk-facts-end");
    for (const old of [...line.children].filter((each) => each !== end)) {
      old.remove();
    }
    for (const [key, value] of facts) {
      const box = element("div");
      box.append(element("dt", "", say(FACT_WORDS[key])), element("dd", "", value || "—"));
      line.insertBefore(box, end);
    }
  };

  // The pane's place: a Nereid's in Status's Split, a Workload's in its own frame; with nothing chosen, Status's item
  // pane says so.
  const place = (route) => {
    const holder = isWorkload(route) ? document.getElementById("workload-split") : statusSplit;
    if (section.parentElement !== holder) {
      holder.append(section);
    }
    nothing.hidden = !section.hidden && section.parentElement === statusSplit;
  };

  const draw = () => {
    if (!state.route) {
      return;
    }
    const { reef, nereid, range } = state.route;
    const workload = isWorkload(state.route);
    const failed = state.absent || Boolean(state.error);
    // Before a Nereid's first answer its pane is drawn on the skeleton's answer, under the kit's data-loading (#2946);
    // the arrival plays when its own are there. A refresh or a range changed keeps the numbers shown.
    const waits = !failed && state.answer === null;
    if (waits) {
      split.loading(section, true);
    }
    const item = workload ? null : state.placeholder ? PLACEHOLDER : home.nereids(statusItems).find((each) => each.reef === reef && each.nereid === nereid) || null;
    const level = item ? home.level(item.status) : "waiting";
    section.dataset.level = level;
    document.getElementById("detail-icon").replaceChildren(icons.icon(document, workload ? "rocket-launch" : home.icon(item || { reef }, reefIcons)));
    document.getElementById("detail-name").textContent = workload ? state.route.workload : nereid;
    const reefs = item ? home.face(item).subtitle : reef;
    document.getElementById("detail-nereid").textContent = workload ? "" : [reefs, `${say("nereid")} ${nereid}`].filter(Boolean).join(" · ");
    const chip = document.getElementById("detail-chip");
    chip.hidden = !item;
    chip.textContent = item ? item.status || "Unknown" : "";
    chip.dataset.tone = LEVEL_TONES[level];
    const reason = document.getElementById("detail-reason");
    reason.hidden = !item || level === "ready" || !item.reason;
    reason.textContent = item && item.reason ? item.reason : "";
    reason.dataset.tone = level === "attention" ? "warn" : "neutral";
    const answer = waits ? home.detailPlaceholder() : state.answer || {};
    if (workload) {
      // The Release's phase, version and Ready message, as the API answers them with the Workload's metrics.
      const phase = typeof answer.phase === "string" ? answer.phase : null;
      const phaseLevel = phase ? envs.phaseLevel(phase) : "waiting";
      section.dataset.level = phaseLevel;
      document.getElementById("detail-nereid").textContent = say("workloadIn", { env: state.route.environment });
      chip.hidden = !phase;
      chip.textContent = phase || "";
      chip.dataset.tone = LEVEL_TONES[phaseLevel];
      reason.hidden = !phase || phaseLevel === "ready" || !answer.message;
      reason.textContent = answer.message || "";
      reason.dataset.tone = phaseLevel === "attention" ? "warn" : "neutral";
      drawFacts([["environment", state.route.environment], ["version", answer.version || null]]);
    } else {
      drawFacts(home.itemFacts(item || { reef, nereid }, language));
    }
    // #2306: one line when the Workload's Environment is under pressure, so the cause shows without going back.
    const pressure = document.getElementById("detail-env-pressure");
    const health = workload ? envs.health(state.health) : null;
    pressure.hidden = !(health && health.state === "pressure");
    pressure.textContent = pressure.hidden ? "" : say("envPressure", { env: state.route.environment, reason: health.reason || "" });
    pressure.dataset.tone = "warn";
    for (const button of section.querySelectorAll("[data-range]")) {
      button.setAttribute("aria-pressed", String(button.dataset.range === range));
    }
    section.setAttribute("aria-busy", String(state.loading || waits));

    const error = document.getElementById("detail-error");
    error.hidden = !failed;
    const ended = !state.absent && Boolean(state.error) && state.ended;
    errorBox(error, ended);
    document.getElementById("detail-error-title").textContent = state.absent ? say("notInstalled") : say(ended ? "signinEnded" : "detailFailed");
    document.getElementById("detail-error-reason").textContent = state.absent || ended ? "" : state.error || "";
    document.getElementById("detail-error-reason").hidden = state.absent;
    document.getElementById("detail-retry").hidden = state.absent;
    const found = !failed ? home.detail(answer, language) : null;
    const noMetrics = document.getElementById("detail-no-metrics");
    noMetrics.hidden = !found || found.metrics;
    noMetrics.textContent = found && found.note ? found.note : say("noMetrics");
    const body = document.getElementById("detail-body");
    body.hidden = !found || !found.metrics;
    drawKinds(waits ? null : found);
    const at = found && found.at ? new Date(found.at) : null;
    // The shell's status bar says Live and the time of the answer (#2944).
    shellLive("nereid", found && !waits ? { on: true, updated: at } : null);
    if (body.hidden) {
      split.loading(section, false);
      return;
    }
    // The skeleton's cards draw the portal's own SVG charts, which grow as the numbers arrive; ECharts once they are there.
    const plotted = !waits && desktop.ready(draw) ? [] : null;
    const resources = [["cpu", found.cpu], ["memory", found.memory]];
    document.getElementById("detail-plots").replaceChildren(...found.signals.map((signal) => {
      const [label, passHint] = SIGNAL_TEXTS[signal.key];
      const api = reef === API_ROW.reef && nereid === API_ROW.nereid;
      const hint = api && REQUEST_HINTS[signal.key] ? REQUEST_HINTS[signal.key] : passHint;
      if (found.workload) {
        // RED is the edge's (#2308): with no route its cards say so; Saturation is the Workload's CPU of its limit.
        if (signal.key !== "saturation" && !found.noRoute) {
          return card(signal.key, say(label), say(hint), signal.value, signal.series, signal.failing, plotted);
        }
        if (signal.key !== "saturation") {
          return card(signal.key, say(label), "", null, null, false, null, found.noRoute ? [[say("noRoute"), true]] : []);
        }
        return card(signal.key, say(label), say("hintCpuLimit"), signal.value, signal.series, false, plotted);
      }
      return card(signal.key, say(label), say(hint), signal.value, signal.series, signal.failing, plotted);
    }), ...resources.map(([key, resource]) => {
      // The request next to the limit (#2177), each on its own short line under the value.
      const notes = [
        [resource.request === null ? say("noRequest") : say("requestOf", { v: resource.request }), resource.request === null],
        // The VPA recommender's target next to the request (#2205); while neither resource has one, how long it takes. A
        // Workload has no VPA (#2305): no line.
        found.workload ? null : resource.recommended !== null
          ? [say("recommendedOf", { v: resource.recommended }), false]
          : [say(found.awaitingRecommendation ? "recommendedSoon" : "noRecommendation"), true],
        [resource.limit === null ? say("noLimit") : say("limitOf", { v: resource.limit }), resource.limit === null],
      ].filter(Boolean);
      return card(key, say(key), "", resource.value, resource.series, false, plotted, notes);
    }));
    if (plotted) {
      desktop.paint(plotted);
    }
    const meters = document.getElementById("detail-meters");
    meters.replaceChildren(...resources.map(([key, resource]) => meterOf(say(key), resource)));
    // With neither limit the card would only repeat "no limit", which the resource cards above already say (#2225).
    meters.hidden = resources.every(([, resource]) => resource.limit === null);
    const facts = [...pair(say("restarts24h"), found.restarts === null ? say("noData") : String(found.restarts), found.restarts ? "detail-bad" : found.restarts === null ? "detail-missing" : "")];
    // The Deployment's ready over desired replicas (#2177): bad while fewer are ready than desired.
    const ready = found.ready;
    const readyLabel = say(found.workload ? "podsReady" : "ready");
    facts.push(...(ready === null
      ? pair(readyLabel, say("noData"), "detail-missing")
      : pair(readyLabel, `${ready.ready ?? "-"}/${ready.desired ?? "-"}`, ready.ready === null || ready.desired === null || ready.ready < ready.desired ? "detail-bad" : "")));
    for (const group of found.waiting) {
      // A key with no text of its own reads as words (requestBytes: "request bytes"), never as raw camelCase.
      const names = group.keys.map((key) => (texts[`missing-${key}`] ? say(`missing-${key}`) : key.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase())).join(", ");
      facts.push(...pair(names.charAt(0).toUpperCase() + names.slice(1), say(group.keys.length === 1 ? "waitsOne" : "waitsMany", { issue: group.issue }), "detail-missing"));
    }
    document.getElementById("detail-pod-facts").replaceChildren(...facts);
    const pods = document.getElementById("detail-pods");
    pods.replaceChildren(...(found.pods.length ? found.pods.map(pod) : [element("li", "pod pod-none", say("noPods"))]));
    // Details, in the side column: what it is and what it asks for.
    const recommended = [found.cpu.recommended, found.memory.recommended].filter(Boolean).join(" · ");
    document.getElementById("detail-details").replaceChildren(...[
      ...(workload ? [[say("factEnvironment"), state.route.environment], [say("workload"), state.route.workload]] : [[say("factReef"), reefs], [say("factNereid"), nereid]]),
      [say("detailVersion"), workload ? answer.version : item && item.version !== "-" ? item.version : null],
      [say("cpuRequest"), found.cpu.request || say("none")],
      [say("memoryRequest"), found.memory.request || say("none")],
      ...(workload ? [] : [[say("detailRecommended"), recommended || say("none")]]),
    ].flatMap(([label, value]) => [element("dt", "", label), element("dd", "", value || "—")]));
    if (!waits) {
      split.loading(section, false);
    }
  };

  const load = async () => {
    if (!state.route || state.placeholder) {
      return;
    }
    state.asked += 1;
    const mine = state.asked;
    const asked = state.route;
    state.loading = true;
    draw();
    try {
      const response = await session.api.get(pathOf(asked));
      const body = await response.json().catch(() => ({}));
      if (mine !== state.asked) {
        return;
      }
      if (response.status === 404) {
        state.absent = true;
        state.answer = null;
        state.health = null;
        state.error = null;
      } else if (!response.ok) {
        throw refused(response, body, `${pathOf(asked)}: ${response.status}`);
      } else {
        state.absent = false;
        state.answer = body;
        state.error = null;
      }
      state.checked = Date.now();
      if (isWorkload(asked) && response.ok) {
        const signals = await session.api.get(envs.signalsPath(asked.environment))
          .then((answer) => (answer.ok ? answer.json() : null)).catch(() => null);
        if (mine === state.asked) {
          state.health = signals ? signals.health : null;
        }
      }
    } catch (error) {
      if (mine === state.asked) {
        state.error = String((error && error.message) || error);
        state.ended = Boolean(error && error.code === SIGNIN_ENDED);
      }
    } finally {
      if (mine === state.asked) {
        state.loading = false;
        draw();
      }
    }
  };

  // The timer follows the range's step; it only asks while the screen is visible.
  const restart = () => {
    window.clearInterval(state.timer);
    state.timer = state.route ? window.setInterval(() => visible() && load(), home.step(state.route.range) * 1000) : null;
  };

  // The skeleton's item (#2946): while the home's first answer is on its way, side by side or with a Nereid's route, the
  // pane shows the skeleton's Nereid, out of a screen reader's way; it goes when a Nereid is opened or none is chosen.
  const hold = (on) => {
    section.toggleAttribute("inert", on);
    if (on) {
      section.setAttribute("aria-hidden", "true");
    } else {
      section.removeAttribute("aria-hidden");
    }
  };
  const skeleton = (on) => {
    if (state.route && !state.placeholder) {
      return;
    }
    if (!on) {
      if (state.placeholder) {
        leave();
      }
      return;
    }
    state.placeholder = true;
    state.route = { reef: PLACEHOLDER.reef, nereid: PLACEHOLDER.nereid, range: home.DEFAULT_RANGE };
    state.answer = null;
    hold(true);
    section.hidden = false;
    place(state.route);
    frame.set({ chosen: true });
    draw();
  };

  const open = (route, { initial = false } = {}) => {
    const was = state.placeholder;
    const same = !was && state.route && routeKey(state.route) === routeKey(route);
    if (!same) {
      state.answer = null;
      state.health = null;
      state.error = null;
      state.absent = false;
      state.fromHome = !initial && !document.getElementById(isWorkload(route) ? "environments" : "status").hidden;
    }
    const changed = !same || state.route.range !== route.range || section.hidden;
    const before = state.route && !was ? routeKey(state.route) : null;
    state.placeholder = false;
    hold(false);
    state.route = route;
    section.hidden = false;
    place(route);
    if (!isWorkload(route)) {
      frame.set({ chosen: true });
    }
    if (!same) {
      section.scrollTop = 0;
    }
    selected = isWorkload(route) ? null : { reef: route.reef, nereid: route.nereid };
    markSelected();
    draw();
    // A choice answers at once: the pane settles with a short fade (#2946).
    if (before && before !== routeKey(route)) {
      split.settle(section);
    }
    if (changed) {
      load();
      restart();
    }
  };

  function leave() {
    window.clearInterval(state.timer);
    state.timer = null;
    state.asked += 1;
    state.route = null;
    state.loading = false;
    state.placeholder = false;
    hold(false);
    split.loading(section, false);
    section.hidden = true;
    place(null);
    frame.set({ chosen: false });
    shellLive("nereid", null);
    selected = null;
    markSelected();
  }

  // A narrow frame showing a Nereid, or a Workload: the shell's back arrow returns to the list (the history's own back
  // when it was opened from there), or to the Workload's Environment.
  document.getElementById("app-back").addEventListener("click", () => {
    if (!coreBack() || !state.route || state.placeholder) {
      return;
    }
    if (isWorkload(state.route)) {
      window.location.replace(envs.envHash(state.route.environment));
      return;
    }
    if (document.getElementById("status").hidden) {
      return;
    }
    if (state.fromHome) {
      window.history.back();
      return;
    }
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  for (const button of section.querySelectorAll("[data-range]")) {
    button.addEventListener("click", () => {
      if (!state.route || state.placeholder || button.dataset.range === state.route.range) {
        return;
      }
      const next = { ...state.route, range: button.dataset.range };
      window.history.replaceState(null, "", hashOf(next));
      open(next);
    });
  }
  document.getElementById("detail-retry").addEventListener("click", retried(document.getElementById("detail-error"), session, load));
  document.addEventListener("visibilitychange", () => {
    if (visible() && Date.now() - state.checked > home.step(state.route.range) * 1000) {
      load();
    }
  });
  // Across 1280 px the charts change kind; a change of scheme redraws them in its colours.
  DESKTOP.addEventListener("change", () => {
    if (!DESKTOP.matches) {
      desktop.dispose();
    }
    draw();
  });
  // A theme chosen, or the device's scheme while automatic (#2357): the charts take the new palette.
  document.addEventListener("nereus-theme", draw);
  redrawDetail = draw;
  statusSkeleton = skeleton;
  return { open, leave, shown: () => !section.hidden && !state.placeholder, workload: () => isWorkload(state.route) };
}

// Pull to refresh (#740): from the top of the home screen, the indicator follows the finger; past the threshold,
// letting go reloads. overscroll-behavior-y: contain (app.css) keeps Chrome's own pull from reloading the page; in a tab
// of Safari on iOS the browser's pull stays, so the portal draws none there (status.js, gesture).
function pullToRefresh(home, load) {
  const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!home.gesture({ standalone, ios })) {
    return;
  }
  const section = document.getElementById("status");
  const indicator = document.getElementById("pull");
  let start = null;
  let ready = false;
  const settle = () => {
    indicator.style.transform = "";
    indicator.removeAttribute("data-pulling");
    indicator.removeAttribute("data-ready");
  };
  section.addEventListener("touchstart", (event) => {
    // The list scrolls in its own pane (#2947): the pull starts only on the list, from its top.
    const list = event.target.closest("#status-list");
    start = list && document.getElementById("status-rows").scrollTop <= 0 && event.touches.length === 1 ? event.touches[0].clientY : null;
    ready = false;
  }, { passive: true });
  section.addEventListener("touchmove", (event) => {
    if (start === null) {
      return;
    }
    const step = home.pull(event.touches[0].clientY - start);
    ready = step.ready;
    indicator.setAttribute("data-pulling", "");
    indicator.toggleAttribute("data-ready", ready);
    indicator.style.transform = `translateY(${step.offset}px)`;
  }, { passive: true });
  const end = () => {
    if (start !== null && ready) {
      load();
    }
    start = null;
    settle();
  };
  section.addEventListener("touchend", end, { passive: true });
  section.addEventListener("touchcancel", () => {
    start = null;
    settle();
  }, { passive: true });
}

// Search or jump to (#2953, the redesign #2942): an icon at the end of the bar's title row that opens the field over
// that row (#3323), as Ctrl K does from anywhere but a text field (jump.js: the ranking, the keys, the listbox). It searches only what the page holds, with no
// call to the API. The index is read when a person types, from what the screens declared, never from a list kept here:
// the destinations of the menu, a Reef's several screens (the tabs of its row), the tabs a mounted screen declared in
// its nereus-heading (#2948), the Nereids and the Environments in memory, and whatever a source added to
// jumpSources gives (Settings with its tabs and its records, Your profile with its tabs). A mounted Reef's screen with a search(text) method is asked for up to five items of
// its own, each { title, line, route }, the route one of that Reef's own screens.
const jumpSources = [];

function searchField(icons, home, envs, places, jump) {
  const named = (name) => () => icons.icon(document, name);
  // A destination's own icon, as the menu draws it.
  const copied = (button) => () => {
    const drawn = button.querySelector("svg");
    return drawn ? drawn.cloneNode(true) : icons.icon(document, "default");
  };
  const nameOf = (button) => (button.querySelector(".label") || button).textContent.trim() || button.getAttribute("aria-label") || "";
  const destinationOf = (id) => document.querySelector(`#tabs [data-tab="${CSS.escape(id)}"]`);
  const entries = () => {
    const found = [];
    for (const button of document.querySelectorAll("#tabs [data-tab]")) {
      found.push({ kind: "screen", title: nameOf(button), line: say("jumpScreen"), icon: copied(button), open: () => button.click() });
    }
    // A Reef with several screens has them as the tabs of its row; a Reef with one is its destination, above.
    const screenTabs = [...document.querySelectorAll("#reef-tabs [data-screen]")];
    const several = (reef) => screenTabs.filter((each) => each.dataset.reef === reef).length > 1;
    for (const tab of screenTabs) {
      const destination = destinationOf(tab.dataset.reef);
      if (destination && several(tab.dataset.reef)) {
        found.push({ kind: "tab", title: tab.textContent.trim(), line: say("jumpTab", { screen: nameOf(destination) }), icon: copied(destination), open: () => tab.click() });
      }
    }
    // The tabs a mounted screen declared (#2948): the shell opens the screen, then tells it the tab.
    for (const [id, heading] of headings) {
      const tab = screenTabs.find((each) => each.dataset.screen === id);
      const destination = tab && destinationOf(tab.dataset.reef);
      if (!destination || several(tab.dataset.reef) || typeof heading.element.tab !== "function") {
        continue;
      }
      for (const own of heading.tabs) {
        found.push({
          kind: "tab", title: own.label, line: say("jumpTab", { screen: nameOf(destination) }), icon: copied(destination),
          open: () => {
            tab.click();
            heading.element.tab(own.id);
          },
        });
      }
    }
    for (const row of home.nereids(statusItems).filter(home.hasNereid)) {
      found.push({ kind: "item", title: row.nereid, line: say("jumpNereid", { reefs: row.reefs.join(" · ") }), icon: named(home.icon(row, reefIcons)), route: home.routeHash({ reef: row.reef, nereid: row.nereid }) });
    }
    for (const row of places.rows()) {
      found.push({ kind: "item", title: row.name, line: row.owner ? say("jumpEnvironmentOf", { owner: row.owner }) : say("jumpEnvironment"), icon: named("workspaces"), route: envs.envHash(row.name) });
    }
    // The core's screens outside the menu's destinations (Settings and its records, Your profile) come as sources.
    return [...found, ...jumpSources.flatMap((source) => source())];
  };
  // What the mounted Reefs' screens offer: each is asked on its own, and a failure of one leaves the others' results.
  const asks = (text) => reefItems.flatMap((item) => {
    const panel = document.querySelector(`#screen > [data-panel="${CSS.escape(item.id)}"]`);
    const element = panel ? panel.querySelector(item.element) : null;
    if (!element || typeof element.search !== "function") {
      return [];
    }
    const own = (route) => {
      const to = reefScreenOf(route);
      return Boolean(to) && to.reef === item.reef;
    };
    return [Promise.resolve().then(() => element.search(text)).then((answer) => jump.offered(answer, own).map((entry) => ({ ...entry, icon: named(item.icon) })))];
  });
  const go = (entry) => {
    if (typeof entry.open === "function") {
      entry.open();
    } else if (window.location.hash === entry.route) {
      window.dispatchEvent(new HashChangeEvent("hashchange"));
    } else {
      window.location.hash = entry.route;
    }
  };
  const part = (id) => document.getElementById(id);
  part("jump-key").textContent = jump.shortcutName(navigator.platform);
  jump.jumpField({
    doc: document, root: part("app-search"), bar: part("app-bar"), field: part("jump-text"), results: part("jump-results"), list: part("jump-list"),
    none: part("jump-none"), opener: part("jump-open"), closer: part("jump-close"), entries, asks, go, glyph: (entry) => entry.icon(),
    // The Environments wall lies over the bar.
    covered: () => !part("env-wall").hidden,
  });
}

async function start() {
  render();
  // The switch works before the settings load, and when they fail.
  document.addEventListener("click", (event) => {
    const option = event.target.closest("[data-language]");
    if (option) {
      choose(option.dataset.language);
    }
    const cycle = event.target.closest("[data-theme-cycle]");
    if (cycle) {
      theme.choose(theme.next());
    }
    const shade = event.target.closest("[data-theme-choice]");
    if (shade) {
      theme.choose(shade.dataset.themeChoice);
    }
  });
  document.addEventListener("nereus-theme", themed);
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  const config = await settings();
  const users = manager(config);
  const login = await import("/login.js");
  let user = null;

  // The push Subscription goes first (it would keep delivering this person's pushes to a shared device), for 3 s at most.
  signOut = async () => {
    await Promise.race([pushLeave(), new Promise((done) => setTimeout(done, 3000))]);
    return users.signoutRedirect({ id_token_hint: user && user.id_token });
  };
  const actions = {
    // The login opens in the portal's language (#789): Keycloak reads ui_locales.
    signin: () => users.signinRedirect({ ui_locales: language, state: { route: window.location.hash } }),
    // After a sign-out, the login is shown for real, not a silent return (spec 0008, step 4).
    "signin-again": () => users.signinRedirect({ prompt: "login", ui_locales: language }),
    // The push Subscription goes first (it would keep delivering this person's pushes to a shared device), for 3 s at most.
    signout: () => signOut(),
    home: () => window.location.assign("/"),
  };
  document.addEventListener("click", (event) => {
    const action = event.target.closest("[data-action]");
    if (action) {
      Promise.resolve(actions[action.dataset.action]()).catch(fail);
    }
  });

  const path = window.location.pathname;
  // The invitation's accept screen (#2890): its card shows before any sign-in, so its path never tries the silent login
  // (login.js). Its sign-in asks Keycloak for Google and marks only { invitation: true } in the login's state: the token
  // crosses the redirect kept by accept.js in the tab, taken out at once back on /callback.
  const invitation = await import("/accept.js");
  // Another account ("Use another account") asks Keycloak for its login again (prompt=login).
  const acceptOn = (signedIn, token) => {
    show("accept");
    return invitation.acceptScreen({
      doc: document,
      section: document.getElementById("accept"),
      lang: language,
      fetcher: portalFetch,
      user: signedIn,
      token,
      ready: (view) => {
        acceptView = view;
      },
      signin: (kept, other) => {
        invitation.keep(sessionStorage, kept);
        const asked = { ui_locales: language, state: { invitation: true }, extraQueryParams: { kc_idp_hint: "google" } };
        return users.signinRedirect(other ? { ...asked, prompt: "login" } : asked).catch(fail);
      },
      // "Open the team" (#3372): the team on its Organization's Teams tab, its Project made the active context first
      // (context.js), or the portal's home; the link's address leaves the history, so Back never opens a used invitation.
      go: async (where, org, project) => {
        window.history.replaceState(null, "", invitation.PATH);
        if (org) {
          try {
            (await import("/context.js")).choose(localStorage, org, project);
          } catch {
            // A browser that refuses its storage (a private window) opens the team with no active Project kept.
          }
        }
        window.location.assign(where);
      },
    });
  };
  if (path === invitation.PATH) {
    await acceptOn(null, invitation.tokenOf(window.location.hash));
    return;
  }
  // A Nereid's screen (#2176) crosses a sign-in redirect as the login's own state: its hash comes back on /callback.
  const route = (state) => (state && typeof state === "object" && typeof state.route === "string" && state.route.startsWith("#/") ? state.route : "");
  if (path === "/callback") {
    let hash = "";
    try {
      user = await users.signinRedirectCallback();
      login.signedInOnce(sessionStorage);
      hash = route(user && user.state);
    } catch (error) {
      // The silent login's "no session here": the start screen with Entrar, no error line (#1256).
      if (!login.quietRefusal(error)) {
        invitation.forget(sessionStorage);
        throw error;
      }
      hash = route(error.state);
    }
    if (invitation.invitationState(user && user.state)) {
      // The link's address again, its token in the fragment (sent nowhere): a reload keeps the invitation until it is
      // accepted or refused for good, and the screen goes back to the card with a sign-in.
      const token = invitation.take(sessionStorage);
      window.history.replaceState(null, "", invitation.urlOf(token));
      await acceptOn(user, token);
      return;
    }
    // Any other return from the login drops a token an abandoned invitation sign-in kept in the tab (#3372).
    invitation.forget(sessionStorage);
    window.history.replaceState(null, "", `/${hash}`);
  } else if (path === "/signed-out") {
    await users.removeUser();
    show("signed-out");
    return;
  } else {
    user = await users.getUser();
    // A new load forgets the user (tokens in memory only): Keycloak answers prompt=none at once, with a code while its
    // session lives, else login_required (spec 0008, #1256). Once per tab, never offline.
    if (login.silentLogin({ path, user, storage: sessionStorage, online: navigator.onLine })) {
      await users.signinRedirect({ prompt: "none", ui_locales: language, state: { route: window.location.hash } });
      return;
    }
  }
  if (!user || user.expired) {
    show("start");
    return;
  }
  const account = await import("/account.js");
  let person = await me(user);
  signedIn(config, person, account);
  // The portal's own icons, then the home screen as the first destination (#740); the account opens from the avatar in
  // the top app bar, as a sheet (#2024).
  const icons = await import("/icons.js");
  const home = await import("/status.js");
  for (const node of document.querySelectorAll("[data-icon]")) {
    node.replaceChildren(icons.icon(document, node.dataset.icon));
  }
  const statusButton = document.querySelector('#tabs [data-tab="status"]');
  statusButton.querySelector(".indicator").append(icons.icon(document, "status"));
  // The home again: on a desktop its split comes back with the Nereid it showed (#1815, slice 2).
  statusButton.addEventListener("click", () => {
    statusScreen.fresh();
    select("status");
    routed();
  });
  // The menu's own controls (#2944): the button that pins it open or folds it to a rail, and Settings at its foot.
  // The pin is the NDS's panel button on the left (#3406, item 16): its strip fills and its arrow turns while pinned.
  const { panelGlyph } = await import("/listrow.js");
  document.getElementById("menu-pin").append(panelGlyph(document));
  document.getElementById("menu-pin").addEventListener("click", () => nav.pin(nav.menu() === "pinned" ? "rail" : "pinned"));
  document.querySelector("#menu-settings .indicator").append(icons.icon(document, "settings"));
  drawPin();
  followCore();
  followLive();
  document.getElementById("menu").append(icons.icon(document, "menu"));
  document.getElementById("menu").addEventListener("click", () => drawer(!document.getElementById("tabs").hasAttribute("data-open")));
  document.getElementById("scrim").addEventListener("click", () => drawer(false));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      drawer(false);
    }
  });
  // The access token outlives none of a talk (#1758): renewed with the refresh token a minute before it expires (a call
  // to the token endpoint the login already makes, no iframe), or at once when the API refuses it. One renew at a time;
  // the user it loads replaces the one signed in, and a screen reads it on every call. Still in memory only.
  let renewing = null;
  const renew = () => {
    // signinSilent goes through the refresh token when the user holds one; with none it would open a hidden iframe,
    // which the portal never does (#1256), so it is not called.
    renewing ??= (user && user.refresh_token
      ? users.signinSilent()
      : Promise.reject(new Error("no refresh token to renew the access token with"))
    ).finally(() => { renewing = null; });
    return renewing;
  };
  users.events.addUserLoaded((renewed) => { user = renewed; });
  users.events.addAccessTokenExpiring(() => renew().catch((error) => console.warn("the access token was not renewed:", error)));
  // A phone's tab in the background runs no timers (#3255): back to it, the token may have expired before the renew
  // above ran. Every call of the API waits for fresh(), which renews first when the token expired or has under a minute
  // left, or waits for the renew on its way; the tab's return starts it at once. A renew that fails leaves the call to
  // its 401, which asks to sign in again.
  const fresh = () => {
    if (renewing) {
      return renewing.catch(() => {});
    }
    const left = user && Number.isFinite(user.expires_at) ? user.expires_at * 1000 - Date.now() : Infinity;
    return left > 60000 ? Promise.resolve() : renew().catch((error) => console.warn("the access token was not renewed:", error));
  };
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") {
      fresh();
    }
  });
  // No Organization yet (#2891, spec 0017): GET /v1/me listed none, so the home is the empty state with the next step
  // can-i allows (create one, or ask for an invitation), and the create-an-Organization flow. Once it ends, /v1/me is read
  // again and the home opens as usual, the new Organization in it. A missing organizations field keeps today's home.
  const onboarding = await import("/onboard.js");
  if (onboarding.noOrganization(person)) {
    const wide = window.matchMedia("(min-width: 1280px)");
    // The loading page stays until can-i answers (at most CHECK_FOR), then the screen is painted and shown at once.
    const next = await onboarding.mayCreate(portalFetch, user.access_token);
    await new Promise((finish) => {
      onboarding.onboardScreen({
        doc: document,
        section: document.getElementById("onboard"),
        lang: language,
        fetcher: portalFetch,
        me: person,
        next,
        recheck: () => onboarding.mayCreate(portalFetch, user.access_token),
        token: () => user.access_token,
        base: config.publicUrl || window.location.origin,
        wide: () => wide.matches,
        nav: navigator,
        qr: async (link) => (await import("/follow-qr.js")).qrImage(link),
        icon: (name) => icons.icon(document, name),
        finish,
        ready: (view) => {
          show("onboard");
          onboardView = view;
          wide.addEventListener("change", () => view.resize());
        },
      });
    });
    onboardView = null;
    document.getElementById("onboard").hidden = true;
    person = await me(user);
    signedIn(config, person, account);
  }
  // A screen whose sign-in ended (#1910: the refresh token outlived by a pause) signs in again by a full redirect; the
  // screen and what it asked to get back cross it as the login's own state (sessionStorage, oidc-client-ts), at most
  // MAX_RESUME characters of JSON, and come back as the user's state.
  const signin = (screen, resume) => {
    const kept = JSON.stringify(resume ?? null);
    const state = kept.length <= MAX_RESUME ? { screen, resume: JSON.parse(kept) } : { screen };
    return users.signinRedirect({ ui_locales: language, state }).catch(fail);
  };
  const returned = user.state;
  const back = returned && typeof returned === "object" && typeof returned.screen === "string" ? returned : null;
  // The portal's own screens sign in again where they are (#3255): the route comes back on /callback.
  const again = () => users.signinRedirect({ ui_locales: language, state: { route: window.location.hash } }).catch(fail);
  // The one api every screen calls the API through (#3255, screens.js bound()): the token read on every call, renewed
  // first when it is about to expire, and once more on a 401 with the call asked again.
  const api = (await import("/screens.js")).bound(() => user.access_token, portalFetch, renew, fresh);
  const session = { user: () => user, renew, signin, back, again, api };
  // The switch never holds the portal back: a failure there leaves it hidden as unsupported, and the rest starts.
  try {
    notificationsSwitch(session, config, await import("/screens.js"), await import("/push.js"));
  } catch (error) {
    console.warn("notifications switch:", error);
  }
  // A portal opened on an Environments' route keeps it (#2946): select() takes the hash away with the home.
  const asked = window.location.hash;
  const split = await import("/split.js");
  select("status");
  const statusScreen = homeScreen(session, icons, home, config, account, split);
  // Settings (#2951): opened from the gear at the menu's foot, and from the language and the theme in the status bar.
  const settingsModule = await import("/settings.js");
  if (settingsModule.routeOf(asked)) {
    window.history.replaceState(null, "", asked);
  }
  settingsView = settingsModule.settingsScreen({
    doc: document,
    section: document.getElementById("settings"),
    split,
    icon: (name) => icons.icon(document, name),
    lang: () => language,
    values: () => ({ theme: theme.choice(), themes: theme.themes, language, menu: nav.menu(), density: prefs.get("density"), first: prefs.get("first"), clock: prefs.get("clock"), live: prefs.get("live") }),
    set: (id, value) => {
      if (id === "theme") {
        theme.choose(value);
      } else if (id === "language") {
        choose(value);
      } else if (id === "menu") {
        nav.pin(value);
      } else {
        prefs.set(id, value);
      }
      settingsView.redraw();
    },
    about: () => ({ status: statusAnswer, screens: allScreens.map((item) => ({ ...item, tab: texts[`tab-${item.reef}-${item.tab}`] || item.tab })), host: instanceAddress ? instanceAddress.host : "" }),
    // A Reef's tab named by the Reef, in the person's language when the portal knows it (#1838).
    reefs: () => settingsTabs.map((item) => ({ ...item, label: texts[`tab-${item.reef}-${item.tab}`] || item.tab })),
    mount: (item, panel) => mountSetting(item, panel),
    shown: (panel, shown) => screenShown(panel, shown),
    changed: () => {
      retitle();
      drawLive();
    },
  });
  const openSettings = (hash) => {
    if (window.location.hash === hash) {
      routed();
    } else {
      window.location.hash = hash;
    }
  };
  document.getElementById("menu-settings").addEventListener("click", () => openSettings(settingsModule.hashOf("general")));
  // Your profile (#2952), in place of the account sheet: the account at the menu's foot, the avatar in the top bar on a phone
  // and the instance in the status bar open it. Its More card opens Settings, a phone's way there.
  const profileModule = await import("/profile.js");
  if (profileModule.routeOf(asked)) {
    window.history.replaceState(null, "", asked);
  }
  profileView = profileModule.profileScreen({
    doc: document,
    section: document.getElementById("profile"),
    icon: (name) => icons.icon(document, name),
    lang: () => language,
    person: () => personShown,
    session: () => ({ ...viaShown, instance: instanceName, instanceHost: instanceAddress ? instanceAddress.host : "", login: instanceAddress ? instanceAddress.login : "" }),
    // A Reef's tab named by the Reef, in the person's language when the portal knows it (#1838).
    reefs: () => profileTabs.map((item) => ({ ...item, label: texts[`tab-${item.reef}-${item.tab}`] || item.tab })),
    mount: (item, panel) => mountSetting(item, panel),
    shown: (panel, shown) => screenShown(panel, shown),
    settings: () => openSettings(settingsModule.hashOf("general")),
    changed: () => {
      retitle();
      drawLive();
    },
    install: window.nereusInstall || null,
  });
  // Install the portal (#2894): This session follows the browser's offer as it comes and goes.
  if (window.nereusInstall) {
    window.nereusInstall.onChange(() => profileView.redraw());
  }
  for (const id of ["menu-account", "avatar", "shell-instance"]) {
    document.getElementById(id).addEventListener("click", () => openSettings(profileModule.hashOf("profile")));
  }
  // What the search (#2953) finds of Settings and of Your profile, read from what each declares now: the screen, its
  // tabs (a Reef's tab placed there too) and, for Settings, each setting's record by its name, at its own route.
  jumpSources.push(() => {
    const glyph = (name) => () => icons.icon(document, name);
    const settingsName = say("settings");
    const profileName = say("profile");
    const tabs = settingsView.declared().tabs;
    return [
      { kind: "screen", title: settingsName, line: say("jumpScreen"), icon: glyph("settings"), route: settingsModule.hashOf("general") },
      { kind: "screen", title: profileName, line: say("jumpScreen"), icon: glyph("me"), route: profileModule.hashOf("profile") },
      ...tabs.map((tab) => ({ kind: "tab", title: tab.label, line: say("jumpTab", { screen: settingsName }), icon: glyph("settings"), route: settingsModule.hashOf(tab.id) })),
      ...profileView.declared().tabs.map((tab) => ({ kind: "tab", title: tab.label, line: say("jumpTab", { screen: profileName }), icon: glyph("me"), route: profileModule.hashOf(tab.id) })),
      ...settingsView.records().map((record) => ({
        kind: "setting", title: record.name, line: say("jumpSettingOf", { tab: (tabs.find((tab) => tab.id === record.tab) || { label: settingsName }).label }),
        icon: glyph("settings"), route: settingsModule.hashOf(record.tab, record.id),
      })),
    ];
  });
  for (const button of document.querySelectorAll("#status-bar [data-setting]")) {
    button.addEventListener("click", () => openSettings(settingsModule.hashOf("general", button.dataset.setting)));
  }
  // The Environments (#2304): a destination once the instance answers for the environment reef; its screens follow the
  // hash, #/environments and #/environments/<name>.
  const envs = await import("/environments.js");
  // A Nereid's numbers (#2176): the item of Status's Split (#2947), or a Workload's (#2305) on their own.
  const detail = nereidScreen(session, icons, home, envs, split, statusScreen.frame);
  statusScreen.load();
  // The route asked for comes back: routed(), below, opens the Environments at once, on their skeleton until the first answer.
  if (envs.envRoute(asked)) {
    window.history.replaceState(null, "", asked);
  }
  const places = environmentsScreen(session, icons, home, envs, split, await import("/state.js"));
  searchField(icons, home, envs, places, await import("/jump.js"));
  // The Organizations (#2892): a destination beside Status when /v1/me lists an Organization of the person; its routes,
  // #/organizations[/organizations/<id>] and #/organizations/open/<id>[/<tab>[/<item>]], list them and open one (#3327).
  const orgs = await import("/organizations.js");
  const teamsModule = await import("/teams.js");
  const projectsModule = await import("/projects.js");
  const switcherModule = await import("/switcher.js");
  {
    // A team's form with the bar's context (#3417): its Organization, the active Project and the panel's one pick, when
    // the context is drawn; without one, the Owner stays as given.
    const teamModule = await import("/team-form.js");
    const teamKit = await import("/actions.js");
    const contextModule = await import("/context.js");
    const deps = () => ({
      doc: document,
      kit: teamKit,
      icon: (name) => icons.icon(document, name),
      lang: () => language,
      fetcher: portalFetch,
      token: () => user.access_token,
      org: () => {
        const id = context ? context.current() : null;
        const found = id ? orgs.organizationsOf(person).find((each) => each.id === id) : null;
        return found ? { id: found.id, name: found.name } : null;
      },
      active: () => (context ? context.project() : null),
      user: () => String((person && person.user) || ""),
      pathOf: (id) => (context ? contextModule.pathOf(context.tree(), id).map((each) => each.name) : []),
      choose: context ? (anchor, options) => context.chooseOne(anchor, options) : null,
    });
    teamForm = {
      newTeam: (anchor, start) => teamModule.newTeam(anchor, deps(), start),
      editTeam: (anchor, args) => teamModule.editTeam(anchor, deps(), args),
      told: (anchor, made, after = "") => teamModule.told(teamKit, anchor, made, language, after),
      saved: (anchor, name) => teamKit.snack(anchor, teamModule.textOf(language).saved(name)),
    };
  }
  if (orgs.organizationsOf(person).length) {
    const { button: orgButton, label: orgLabel } = destinationButton(icons, "organizations", "apartment");
    orgLabel.dataset.text = "organizations";
    orgLabel.textContent = say("organizations");
    statusButton.after(orgButton);
    const wideWindow = window.matchMedia("(min-width: 1280px)");
    // The view's settings kept on this device (#3259, #3293): the list's width, the detail folded away, the orders and
    // groups. A browser that refuses its storage (a private window) keeps nothing.
    const orgKept = {
      get: (key) => {
        try {
          return window.localStorage.getItem(key);
        } catch {
          return null;
        }
      },
      set: (key, value) => {
        try {
          if (value === null) {
            window.localStorage.removeItem(key);
          } else {
            window.localStorage.setItem(key, value);
          }
        } catch {
          // Nothing kept.
        }
      },
    };
    // The context in the bar (#3292, in place of #2893's switcher): the current Organization, the route's or the last one
    // chosen in this browser, and the active Project kept for it; a pick of another Organization opens its screen from
    // any screen. It draws again on every route (routed) and after /v1/me is read again.
    const contextModule = await import("/context.js");
    inActiveProject = (items) => (context ? contextModule.inProject(items, context.project()) : items);
    context = contextModule.contextPanel({
      doc: document,
      nav: document.getElementById("context-crumb"),
      kit: await import("/actions.js"),
      icon: (name) => icons.icon(document, name),
      me: () => person,
      hash: () => window.location.hash,
      // A browser that refuses its storage (a private window) still switches, keeping nothing.
      storage: (() => {
        try {
          return window.localStorage;
        } catch {
          return null;
        }
      })(),
      go: (hash) => {
        window.location.hash = hash;
      },
      fetcher: portalFetch,
      token: () => user.access_token,
      lang: () => language,
      wide: window.matchMedia("(min-width: 600px)"),
      // The Environments and the Teams (#3293) read the active Project.
      changed: () => {
        places.rescope();
        if (teamsView) {
          teamsView.rescope();
        }
        if (projectsView) {
          projectsView.rescope();
        }
        // The Organizations mark the active Project in the current Organization's tree (#3327).
        if (orgView) {
          orgView.redraw();
        }
      },
    });
    places.rescope();
    orgView = orgs.organizationsScreen({
      doc: document,
      section: document.getElementById("organizations"),
      split,
      kit: await import("/actions.js"),
      icon: (name) => icons.icon(document, name),
      lang: () => language,
      fetcher: portalFetch,
      token: () => user.access_token,
      me: () => person,
      reloadMe: async () => {
        person = await me(user);
        signedIn(config, person, account);
        context.draw();
        context.reload();
      },
      current: () => context.current(),
      project: () => context.project(),
      activate: (id) => context.activate(id),
      anchor: () => document.getElementById("shell-fab"),
      changed: () => {
        retitle();
        drawLive();
      },
      focusBack: () => {
        const back = document.getElementById("app-back");
        if (!back.hidden) {
          back.focus({ preventScroll: true });
        }
      },
      kept: orgKept,
      newEnvironment: (project, anchor) => places.newEnvironment(project, anchor || document.getElementById("shell-fab")),
      // An opened Organization's Project and team open on their own screens, their back arrow returning here (#3327).
      openProject: (id, from) => projectsView.openFrom(id, from),
      openTeam: (id, from) => teamsView.openFrom(id, from),
    });
    wideWindow.addEventListener("change", () => orgView.redraw());
    // The menu's Organizations always lands on the list, from an opened Organization too (#3327).
    orgButton.addEventListener("click", () => {
      if (window.location.hash === orgs.hashOf({})) {
        routed();
      } else {
        window.location.hash = orgs.hashOf({});
      }
    });
    if (orgs.routeOf(asked)) {
      window.history.replaceState(null, "", asked);
    }
    // The Teams (#3293): beside the Organizations; #/teams[/<tab>[/<item>]] and #/teams/open/<team>[/<tab>[/<item>]],
    // the Organizations' old team routes landing here (teamsModule.legacyOf).
    const { button: teamsButton, label: teamsLabel } = destinationButton(icons, "teams", "groups");
    teamsLabel.dataset.text = "teams";
    teamsLabel.textContent = say("teams");
    orgButton.after(teamsButton);
    teamsView = teamsModule.teamsScreen({
      doc: document,
      section: document.getElementById("teams"),
      split,
      kit: await import("/actions.js"),
      icon: (name) => icons.icon(document, name),
      lang: () => language,
      fetcher: portalFetch,
      token: () => user.access_token,
      me: () => person,
      reloadMe: async () => {
        person = await me(user);
        signedIn(config, person, account);
        context.draw();
        context.reload();
      },
      current: () => context.current(),
      project: () => context.project(),
      base: config.publicUrl || window.location.origin,
      nav: navigator,
      qr: async (link) => (await import("/follow-qr.js")).qrImage(link),
      wide: () => wideWindow.matches,
      anchor: () => document.getElementById("shell-fab"),
      changed: () => {
        retitle();
        drawLive();
      },
      focusBack: () => {
        const back = document.getElementById("app-back");
        if (!back.hidden) {
          back.focus({ preventScroll: true });
        }
      },
      kept: orgKept,
      teamForm,
    });
    wideWindow.addEventListener("change", () => teamsView.redraw());
    // The menu's Teams always lands on the Teams tab, from an opened team too.
    teamsButton.addEventListener("click", () => {
      if (window.location.hash === teamsModule.hashOf({})) {
        routed();
      } else {
        window.location.hash = teamsModule.hashOf({});
      }
    });
    if (teamsModule.routeOf(asked) || teamsModule.legacyOf(asked)) {
      window.history.replaceState(null, "", asked);
    }
    // The Projects (#3326): between the Organizations and the Teams; #/projects[/projects/<project>] and
    // #/projects/open/<project>[/<tab>[/<item>]]. Open never changes the bar's context; Make active does.
    const { button: projectsButton, label: projectsLabel } = destinationButton(icons, "projects", "account-tree");
    projectsLabel.dataset.text = "projects";
    projectsLabel.textContent = say("projects");
    orgButton.after(projectsButton);
    projectsView = projectsModule.projectsScreen({
      doc: document,
      section: document.getElementById("projects"),
      split,
      kit: await import("/actions.js"),
      icon: (name) => icons.icon(document, name),
      lang: () => language,
      fetcher: portalFetch,
      token: () => user.access_token,
      me: () => person,
      current: () => context.current(),
      project: () => context.project(),
      activate: (id) => context.activate(id),
      anchor: () => document.getElementById("shell-fab"),
      changed: () => {
        retitle();
        drawLive();
      },
      focusBack: () => {
        const back = document.getElementById("app-back");
        if (!back.hidden) {
          back.focus({ preventScroll: true });
        }
      },
      kept: orgKept,
      newEnvironment: (project, anchor) => places.newEnvironment(project, anchor || document.getElementById("shell-fab")),
      teamForm,
    });
    wideWindow.addEventListener("change", () => projectsView.redraw());
    // The menu's Projects always lands on the Projects tab, from an opened Project too.
    projectsButton.addEventListener("click", () => {
      if (window.location.hash === projectsModule.hashOf({})) {
        routed();
      } else {
        window.location.hash = projectsModule.hashOf({});
      }
    });
    if (projectsModule.routeOf(asked)) {
      window.history.replaceState(null, "", asked);
    }
  }
  // The button joins the bar, beside Status, only once the API answered the Environments.
  const { button: envButton, label: envLabel } = destinationButton(icons, "environments", "workspaces");
  envLabel.dataset.text = "environments";
  envLabel.textContent = say("environments");
  envButton.addEventListener("click", () => {
    places.fresh();
    if (window.location.hash === envs.envHash(null)) {
      routed();
    } else {
      window.location.hash = envs.envHash(null);
    }
  });
  const arrange = () => {
    if (navigation) {
      setNav(navigation(document.querySelectorAll("#tabs [data-tab]").length));
    }
    return arrangeDrawer();
  };
  const join = () => {
    statusButton.after(envButton);
    // Opened by their route before the answer (#2946): the destination is the current one.
    if (!document.getElementById("environments").hidden) {
      envButton.setAttribute("aria-current", "page");
      retitle();
    }
    return arrange();
  };
  // The count is whole from here: the menu's mode follows it (arrange, or reefScreens when the screens come later), and
  // the menu shows once the screens laid it out too.
  const known = (laid) => {
    environmentsKnown = true;
    return laid.then(() => menuLaidOut && menuReady());
  };
  // Opened by their route, the menu is complete while the first answer is on its way (#2948, the mockup's Hold); an API
  // that serves no Environments takes the destination away again.
  if (envs.envRoute(asked)) {
    known(join());
  }
  places.load();
  places.answered.then(() => {
    if (!places.served()) {
      envButton.remove();
      return known(arrange());
    }
    return known(join());
  });
  // An answer that never comes keeps no menu away: past the wait, the menu shows with the destinations it knows, and a late
  // answer changes the count as it did before the wait.
  setTimeout(() => {
    if (!environmentsKnown) {
      known(arrange());
    }
  }, ENVIRONMENTS_WAIT_MS);
  // A Nereid (#2176) follows the hash: its route opens it beside the list (#2947), any other hash shows the list, side by
  // side with the first Nereid needing attention chosen (status.js, firstPick), which the URL does not name. A narrow frame
  // shows one pane. A reef's screen keeps the whole width.
  function routed(initial = false) {
    // The bar's context (#3292) follows every route: an Organization's route makes it current (#2893).
    if (context) {
      context.draw();
    }
    // The Organizations' old team routes (#3259) and the accept screen's team link (#3372) land on the Teams screen
    // (#3293), their Organization kept as the current one so the bar names it.
    const legacy = teamsView ? teamsModule.legacyOf(window.location.hash) : null;
    if (legacy) {
      if (orgs.organizationsOf(person).some((each) => each.id === legacy.org)) {
        try {
          switcherModule.keep(window.localStorage, legacy.org);
        } catch {
          // A browser that refuses its storage keeps the current Organization.
        }
      }
      window.history.replaceState(null, "", legacy.hash);
      if (context) {
        context.draw();
      }
    }
    // The Projects (#3326): #/projects/...
    const projectsRoute = projectsView ? projectsModule.routeOf(window.location.hash) : null;
    if (projectsRoute) {
      if (detail.shown()) {
        detail.leave();
      }
      select("projects");
      projectsView.open(projectsRoute);
      return;
    }
    // The Teams (#3293): #/teams/...
    const teamsRoute = teamsView ? teamsModule.routeOf(window.location.hash) : null;
    if (teamsRoute) {
      if (detail.shown()) {
        detail.leave();
      }
      select("teams");
      teamsView.open(teamsRoute);
      return;
    }
    // The Organizations (#2892): #/organizations/<id>/...
    const orgRoute = orgView ? orgs.routeOf(window.location.hash) : null;
    if (orgRoute) {
      if (detail.shown()) {
        detail.leave();
      }
      select("organizations");
      orgView.open(orgRoute);
      return;
    }
    // Your profile (#2952): #/profile/<tab>.
    const profile = profileModule.routeOf(window.location.hash);
    if (profile) {
      if (detail.shown()) {
        detail.leave();
      }
      select("profile");
      profileView.open(profile);
      return;
    }
    // Settings (#2951): #/settings/<tab>/<setting>.
    const setting = settingsModule.routeOf(window.location.hash);
    if (setting) {
      if (detail.shown()) {
        detail.leave();
      }
      select("settings");
      settingsView.open(setting);
      return;
    }
    // One Workload's screen (#2305): the whole width of the Environments, on a phone and on a desktop alike.
    const workload = envs.workloadRoute(window.location.hash);
    if (workload) {
      select("environments");
      show("workload");
      detail.open(workload, { initial });
      retitle();
      return;
    }
    // The Environments wall (#2738): over everything, the whole window.
    if (envs.wallRoute(window.location.hash)) {
      if (detail.shown()) {
        detail.leave();
      }
      select("environments");
      places.wall(true);
      return;
    }
    places.wall(false);
    const place = envs.envRoute(window.location.hash);
    if (place) {
      if (detail.shown()) {
        detail.leave();
      }
      select("environments");
      places.open(place.name);
      return;
    }
    // A reef's screen (#2222): #/<reef>/<tab>/... opens that tab, and the screen reads the rest of the hash.
    const reefItem = openReefScreen ? reefScreenOf(window.location.hash) : null;
    if (reefItem) {
      if (detail.shown()) {
        detail.leave();
      }
      openReefScreen(reefItem);
      return;
    }
    const found = home.route(window.location.hash);
    if (!found && document.getElementById("status").hidden) {
      // A Workload's screen left by its route: the home again.
      if (document.getElementById("workload").hidden) {
        return;
      }
      detail.leave();
    }
    if (document.getElementById("status").hidden) {
      select("status");
    }
    const target = found || statusScreen.first();
    if (target) {
      detail.open(target, { initial });
    } else if (detail.shown()) {
      detail.leave();
    }
  }
  window.addEventListener("hashchange", () => routed());
  statusLayout = () => {
    if (!document.getElementById("status").hidden) {
      routed();
    }
  };
  // The first rows arrived: side by side with nothing chosen, the first pick shows; with none, the skeleton's item goes.
  statusLoaded = () => {
    if (!detail.shown() && !document.getElementById("status").hidden) {
      routed();
    }
    statusSkeleton(false);
  };
  wireBack(icons);
  routed(true);
  reefScreens(session, icons).catch((error) => {
    console.warn("the reefs' screens did not load:", error);
    // The portal's own destinations still show.
    return arrangeDrawer().then(menuReady);
  });
}

start().catch(fail);
