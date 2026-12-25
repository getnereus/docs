// The words of the test live view (#3766), in en and pt-BR, and its times.

const two = (value) => String(value).padStart(2, "0");

// 45s, 3m05s, 1h02m.
export function durationOf(value) {
  const all = Math.max(0, Math.round(value));
  if (all < 60) return `${all}s`;
  if (all < 3600) return `${Math.floor(all / 60)}m${all % 60 ? `${two(all % 60)}s` : ""}`;
  const minutes = Math.floor((all % 3600) / 60);
  return `${Math.floor(all / 3600)}h${minutes ? `${two(minutes)}m` : ""}`;
}

// The same in four characters at most, under a bar: 45s, 21m.
export const shortOf = (value) => (value < 60 ? durationOf(value) : `${Math.round(value / 60)}m`);

export function ago(value, lang) {
  // Far back, the minutes say nothing.
  const time = value >= 2 * 86400 ? `${Math.floor(value / 86400)}d` : value >= 36000 ? `${Math.floor(value / 3600)}h` : durationOf(value < 60 ? value : Math.floor(value / 60) * 60);
  return lang === "pt-BR" ? `há ${time}` : `${time} ago`;
}

export const clockOf = (time, lang) => new Intl.DateTimeFormat(lang, { hour: "2-digit", minute: "2-digit", hour12: false }).format(time);

const WORDS = {
  en: {
    state: { running: "Running", waiting: "Waiting", failed: "Failed", passed: "Passed", stopped: "Stopped", lost: "Lost contact" },
    count: { failed: "failed", lost: "lost contact", running: "running", waiting: "waiting" },
    why: { failed: "Shown first: it failed", lost: "Shown first: it lost contact", longest: "Shown first: the longest running", chosen: "You chose this run" },
    list: "The runs", item: "The run on the main shot", all: "All checks", close: "Back to automatic", widen: "Show the run alone", narrow: "Show the list",
    failing: (check) => `${check} failed`, lostOne: (check) => `${check} lost contact`, noSign: (time) => `no sign of life for ${time}`,
    noneFailing: "No check is failing", noneMineFailing: "None of your checks is failing",
    lastFailure: (when) => `The last failure, ${when}, has passed since`, oldFailure: (when) => `The last failure was ${when}`, noFailure: "No failure in the last hour",
    pickedOn: { running: "Only what is running. Touch the count again for the whole screen", waiting: "Only what is waiting. Touch the count again for the whole screen" },
    none: "None", mine: "Mine", mineOn: (hidden) => `Only your runs and your agents': ${hidden === 1 ? "1 other run is" : `${hidden} other runs are`} not shown`,
    mineUnknown: "Everyone's runs: who you are could not be read, so Mine cannot choose yours", more: (count) => `and ${count} more`, unread: "The history could not be read.", reading: "Reading the history…",
    progress: "In progress", noneRunning: "No run is in progress.", noneMineRunning: "None of your runs is in progress.",
    shortOne: (check, time) => `${check}, ${time}`, shortMany: (count) => `${count} short checks`, onMain: (check) => `${check} is on the main shot`, startedAs: (title) => `started as “${title}”`,
    look: "Needs a look", failedHour: "Failed in the last hour", passedSince: "Passed since", notSince: "Not passed since", after: (time) => `after ${time}`,
    agent: "Agent", person: "Person", nobody: "not recorded", terminal: "own terminal", started: (time) => `started ${time}`, ended: (state, when) => `${state.toLowerCase()} ${when}`,
    of: (time) => `of ${time}`, noBudget: "no budget", left: (time) => `${time} left in the budget`, over: (time) => `${time} over budget`, under: (time) => `${time} under budget`, lastSeen: "when last seen",
    now: "Now", at: (step) => `At step ${step}`, noStep: "The run has not said its step yet", waitsFor: (step, what) => (step ? `Step ${step} waits for ${what}` : `Waits for ${what}`),
    failedAfter: (time) => `Failed after ${time}`, endedAfter: (state, time) => `${state} after ${time}`,
    lostWords: (time) => `It may still run: its machine can be asleep or offline. Its last sign came at ${time}.`,
    stepsPassed: (when) => `The steps of the last passing run with recorded steps, ${when}`, stepsOwn: "Its steps", waited: (time) => `${time} of it waiting`,
    stepsUnread: "The steps of the last passing run could not be read.", stepsNone: "No steps of a passing run of this check were found.",
    stepsMissing: "This run's own steps are not here: only those of a check's last runs are read, once recorded.",
    quiet: "Nothing is running", quietMine: "None of your runs is in progress", quietShort: "Only short checks are running", quietLine: "A run gets the main shot once it has run for 30 seconds.", lastRuns: "The last runs",
    lastRun: (check, state, when) => `The last run, ${check}, ${state} ${when}.`,
    noLast: "No run ended in the last hour.",
    layers: "Each layer against its budget", layersLine: "the median of its last passing runs, and how its last runs ended", overCount: (count) => (count === 1 ? "1 layer over budget" : `${count} layers over budget`),
    within: "Every layer is within its budget", withinList: (names) => `Within budget: ${names}.`, noBudgetList: (names) => `No budget: ${names}.`, noRunList: (names) => `No passing run: ${names}.`,
    badge: { over: "Over", within: "Within", none: "No budget", unknown: "No passing run" }, ends: (failed, all) => `${failed} of the last ${all} runs failed`, layersFailed: "The layers could not be read.",
    noAccess: "You have no approved Access to nereus-checks", noAccessLine: "This screen reads the data product nereus-checks. Its owner has to approve an Access for you before any run shows here.",
    noData: "No check run is recorded yet", noDataLine: "The data product nereus-checks holds no run. The first check that runs and reports shows up here by itself.",
    tabs: { live: "Live", history: "History" }, groupBy: "Group by", groups: { layer: "Layer", check: "Check", who: "Who ran it", machine: "Machine" }, budget: "Budget",
    shows: {
      layer: (most) => `The last ${most} runs of each layer, the newest at the right`, check: (most) => `The last ${most} runs of each check, the newest at the right`,
      who: (most) => `Of each layer's last 20 runs, up to ${most} a person or agent, the newest at the right`, machine: (most) => `Of each layer's last 20 runs, up to ${most} a machine, the newest at the right`,
    },
    laneRuns: (all, failed) => `${all === 1 ? "1 run" : `${all} runs`}, ${failed || "none"} failed`, median: (time) => `median ${time}`, budgetOf: (time) => `budget ${time}`, together: "for all its checks together",
    lastFailures: "The last failures", noFailures: "No failure", moreFailures: (count) => `${count} more`, moreLanes: (count) => `${count} more, whose last run is older, are not shown.`, failuresOf: (name) => `${name}: last failures`, noneRead: "No run is recorded.", noneMineRead: "None of the runs read is yours.",
    allLayers: "All", ofLayer: (time) => `of ${time}, the budget of its whole layer`, firstFailure: "The first test that failed", closeSheet: "Close",
    failed: "The live runs could not be read", retry: "Try again",
  },
  "pt-BR": {
    state: { running: "Rodando", waiting: "Esperando", failed: "Falhou", passed: "Passou", stopped: "Parado", lost: "Sem contato" },
    count: { failed: "com falha", lost: "sem contato", running: "rodando", waiting: "esperando" },
    why: { failed: "Em destaque: falhou", lost: "Em destaque: perdeu o contato", longest: "Em destaque: o que roda há mais tempo", chosen: "Você escolheu este" },
    list: "As execuções", item: "A execução em destaque", all: "Todos os checks", close: "Voltar ao automático", widen: "Mostrar só a execução", narrow: "Mostrar a lista",
    failing: (check) => `${check} falhou`, lostOne: (check) => `${check} perdeu o contato`, noSign: (time) => `sem sinal de vida há ${time}`,
    noneFailing: "Nenhum check está falhando", noneMineFailing: "Nenhum check seu está falhando",
    lastFailure: (when) => `A última falha, ${when}, já passou depois`, oldFailure: (when) => `A última falha foi ${when}`, noFailure: "Nenhuma falha na última hora",
    pickedOn: { running: "Só o que está rodando. Toque de novo na contagem para ver a tela inteira", waiting: "Só o que está esperando. Toque de novo na contagem para ver a tela inteira" },
    none: "Nenhum", mine: "Meus", mineOn: (hidden) => `Só as suas execuções e as dos seus agentes: ${hidden === 1 ? "1 outra não aparece" : `${hidden} outras não aparecem`}`,
    mineUnknown: "As execuções de todos: não foi possível ler quem você é, então Meus não consegue escolher as suas", more: (count) => `e mais ${count}`, unread: "Não foi possível ler o histórico.", reading: "Lendo o histórico…",
    progress: "Em andamento", noneRunning: "Nenhuma execução em andamento.", noneMineRunning: "Nenhuma execução sua em andamento.",
    shortOne: (check, time) => `${check}, ${time}`, shortMany: (count) => `${count} checks curtos`, onMain: (check) => `${check} está em destaque`, startedAs: (title) => `começou como “${title}”`,
    look: "Precisa de atenção", failedHour: "Falharam na última hora", passedSince: "Já passou depois", notSince: "Ainda não passou", after: (time) => `depois de ${time}`,
    agent: "Agente", person: "Pessoa", nobody: "não registrado", terminal: "terminal próprio", started: (time) => `começou às ${time}`, ended: (state, when) => `${state.toLowerCase()} ${when}`,
    of: (time) => `de ${time}`, noBudget: "sem limite", left: (time) => `faltam ${time} para o limite`, over: (time) => `${time} acima do limite`, under: (time) => `${time} abaixo do limite`, lastSeen: "no último sinal",
    now: "Agora", at: (step) => `Na etapa ${step}`, noStep: "A execução ainda não disse a etapa", waitsFor: (step, what) => (step ? `A etapa ${step} espera por ${what}` : `Espera por ${what}`),
    failedAfter: (time) => `Falhou depois de ${time}`, endedAfter: (state, time) => `${state} depois de ${time}`,
    lostWords: (time) => `Talvez ainda rode: a máquina pode estar suspensa ou sem rede. O último sinal veio às ${time}.`,
    stepsPassed: (when) => `As etapas da última execução que passou com etapas registradas, ${when}`, stepsOwn: "As suas etapas", waited: (time) => `${time} em espera`,
    stepsUnread: "Não foi possível ler as etapas da última execução que passou.", stepsNone: "Nenhuma etapa de uma execução que passou deste check foi encontrada.",
    stepsMissing: "As etapas desta execução não estão aqui: só as das últimas execuções de um check são lidas, depois de registradas.",
    quiet: "Nada está rodando", quietMine: "Nenhuma execução sua em andamento", quietShort: "Só checks curtos estão rodando", quietLine: "Uma execução vai para o destaque depois de rodar por 30 segundos.", lastRuns: "As últimas execuções",
    lastRun: (check, state, when) => `A última execução, ${check}: ${state}, ${when}.`,
    noLast: "Nenhuma execução terminou na última hora.",
    layers: "Cada camada e o seu limite", layersLine: "a mediana das últimas execuções que passaram, e como as últimas terminaram", overCount: (count) => (count === 1 ? "1 camada acima do limite" : `${count} camadas acima do limite`),
    within: "Todas as camadas estão dentro do limite", withinList: (names) => `Dentro do limite: ${names}.`, noBudgetList: (names) => `Sem limite: ${names}.`, noRunList: (names) => `Sem execução que passou: ${names}.`,
    badge: { over: "Acima", within: "Dentro", none: "Sem limite", unknown: "Nenhuma passou" }, ends: (failed, all) => `${failed} das últimas ${all} execuções falharam`, layersFailed: "Não foi possível ler as camadas.",
    noAccess: "Você não tem um Access aprovado para nereus-checks", noAccessLine: "Esta tela lê o produto de dados nereus-checks. O dono dele precisa aprovar um Access para você antes de qualquer execução aparecer aqui.",
    noData: "Nenhuma execução registrada ainda", noDataLine: "O produto de dados nereus-checks não tem nenhuma execução. A primeira que rodar e avisar aparece aqui sozinha.",
    tabs: { live: "Ao vivo", history: "Histórico" }, groupBy: "Agrupar por", groups: { layer: "Camada", check: "Check", who: "Quem rodou", machine: "Máquina" }, budget: "Limite",
    shows: {
      layer: (most) => `As últimas ${most} execuções de cada camada, a mais nova à direita`, check: (most) => `As últimas ${most} execuções de cada check, a mais nova à direita`,
      who: (most) => `Das últimas 20 execuções de cada camada, até ${most} por pessoa ou agente, a mais nova à direita`, machine: (most) => `Das últimas 20 execuções de cada camada, até ${most} por máquina, a mais nova à direita`,
    },
    laneRuns: (all, failed) => `${all === 1 ? "1 execução" : `${all} execuções`}, ${failed === 1 ? "1 falhou" : failed ? `${failed} falharam` : "nenhuma falhou"}`, median: (time) => `mediana ${time}`, budgetOf: (time) => `limite ${time}`, together: "para todos os seus checks juntos",
    lastFailures: "As últimas falhas", noFailures: "Nenhuma falha", moreFailures: (count) => `mais ${count}`, moreLanes: (count) => `Mais ${count}, de última execução mais antiga, não aparecem.`, failuresOf: (name) => `${name}: últimas falhas`, noneRead: "Nenhuma execução registrada.", noneMineRead: "Nenhuma das execuções lidas é sua.",
    allLayers: "Todas", ofLayer: (time) => `de ${time}, o limite da camada inteira`, firstFailure: "O primeiro teste que falhou", closeSheet: "Fechar",
    failed: "Não foi possível ler as execuções ao vivo", retry: "Tentar de novo",
  },
};

export const wordsOf = (lang) => WORDS[lang === "pt-BR" ? "pt-BR" : "en"];
