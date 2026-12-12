// UI strings shared by the layout and the shared components, in English and Simplified Chinese.
//
//   import { t, pick } from '../components/site/i18n';
//   t(lang, 'nav.why')                       // 'Why' or '为什么'
//   pick(lang, { en: 'Hello', 'zh-cn': '你好' })  // one-off strings in a page
//
// Add a key to both languages; `t` falls back to English and then to the key itself, so a missing
// Chinese string shows up as English rather than breaking the build.
import spec from '../../data/spec-source.json';
import { type Lang, localePath } from '../locale';

export type { Lang };

const en = {
	'site.name': 'Kit Harness Protocol',
	'site.short': 'KHP',
	'site.description':
		'The Kit Harness Protocol (KHP) says how an AI agent uses a kit, a program that makes one kind of file workable by AI. A kit is an MCP server that follows KHP’s tool conventions.',
	'skip': 'Skip to content',
	'nav.label': 'Main',
	'nav.why': 'Why',
	'nav.innovations': 'Innovations',
	'nav.cases': 'Cases',
	'nav.docs': 'Docs',
	'nav.connect': 'Connect an agent',
	'nav.connect.desc': 'Register a kit in Claude Code, Codex, or any MCP client',
	'nav.implement': 'Implement a kit',
	'nav.implement.desc': 'What a basic kit needs, step by step',
	'nav.conformance': 'Tiers and khp check',
	'nav.conformance.desc': 'The three tiers and how they are tested',
	'nav.spec': 'Spec',
	'nav.updates': 'Updates',
	'nav.about': 'About',
	'nav.home': 'Home',
	'menu.open': 'Open menu',
	'menu.close': 'Close menu',
	'search': 'Search',
	'theme.toLight': 'Switch to light theme',
	'theme.toDark': 'Switch to dark theme',
	'lang.switch': '简体中文',
	'lang.switchLabel': '阅读中文版',
	'github': 'The specification on GitHub (kitharness/kitharness)',
	'badge.title': 'Current specification version',
	'footer.nav': 'Site links',
	'footer.protocol': 'Protocol',
	'footer.docs': 'Documentation',
	'footer.project': 'Project',
	'footer.spec': 'Specification source: GitHub (kitharness/kitharness)',
	'footer.ref': 'Reference implementation: Kition (developer.kition.ai)',
	'footer.disclosure': 'KHP is maintained by Kition, which also makes the reference implementation.',
	'footer.licence': 'The specification text is licensed under the Apache License 2.0.',
	'footer.notice': 'All product names, logos, and brands are property of their respective owners.',
	'footer.source': 'Specification pages copied from kitharness/kitharness at',
	'copy': 'Copy',
	'copied': 'Copied',
	'copy.label': 'Copy code to clipboard',
	'replay.play': 'Play',
	'replay.pause': 'Pause',
	'replay.back': 'Previous step',
	'replay.forward': 'Next step',
	'replay.restart': 'Restart',
	'replay.step': 'Step',
	'replay.of': 'of',
	'replay.log': 'Call log',
	'replay.preview': 'Preview',
	'replay.scripted': 'scripted client, no model',
	'replay.recording': 'Recording',
	'replay.illustration': 'Illustration',
	'replay.recorded': 'Recorded',
	'replay.kit': 'kit',
	'replay.commit': 'commit',
	'replay.source': 'source',
	'replay.illustrationNote': 'Illustration from the specification’s worked example, not a recording.',
	'replay.rolledBack': 'rolled back',
	'replay.changed': 'changed',
	'replay.noDiagnostics': 'No diagnostics',
	'replay.found': 'found',
	'replay.document': 'Document as the kit reports it',
	'replay.previewNote': 'Drawn from the kit’s inspect results; this basic kit renders no images.',
	'replay.previewFrom': 'preview from step {n}',
	'replay.builtFromSource': 'The kit was built from its public repository at that commit.',
	'replay.renderedByKit': 'The pictures are the previews the kit rendered during the session.',
	'tag.measured': 'Measured',
	'tag.derived': 'Derived',
	'tag.conjecture': 'Conjecture',
	'tag.demo': 'Demo',
	'tag.example': 'Example',
	'tag.illustration': 'Illustration',
	'tag.measured.title': 'A result measured in the benchmark',
	'tag.derived.title': 'Follows from the specification or from a measured result',
	'tag.conjecture.title': 'Expected, not yet tested',
	'tag.demo.title': 'Computed in the page from the protocol’s rules; not experimental data',
	'tag.example.title': 'One recorded session; an example, not a statistic',
	'tag.illustration.title': 'Drawn to explain; not a recording',
	'flow.title': 'One call through KHP',
	'flow.person': 'Person',
	'flow.agent': 'Agent harness',
	'flow.kit': 'Kit',
	'flow.file': 'file',
} as const;

export type UIKey = keyof typeof en;

const zh: Partial<Record<UIKey, string>> = {
	'site.description':
		'Kit Harness Protocol（KHP）规定 AI agent 怎样使用 kit：让 AI 能处理某一类文件的程序。一个 kit 就是遵循 KHP 工具约定的 MCP 服务器。',
	'skip': '跳到正文',
	'nav.label': '主导航',
	'nav.why': '为什么',
	'nav.innovations': '创新点',
	'nav.cases': '案例',
	'nav.docs': '文档',
	'nav.connect': '让 agent 接入',
	'nav.connect.desc': '在 Claude Code、Codex 或任何 MCP 客户端里注册 kit',
	'nav.implement': '实现一个 kit',
	'nav.implement.desc': '一个 basic kit 需要什么，一步步来',
	'nav.conformance': '等级和 khp check',
	'nav.conformance.desc': '三个等级，以及怎样测试',
	'nav.spec': '规范',
	'nav.updates': '动态',
	'nav.about': '关于',
	'nav.home': '首页',
	'menu.open': '打开菜单',
	'menu.close': '关闭菜单',
	'search': '搜索',
	'theme.toLight': '切换到浅色',
	'theme.toDark': '切换到深色',
	'lang.switch': 'English',
	'lang.switchLabel': 'Read in English',
	'github': 'GitHub 上的规范（kitharness/kitharness）',
	'badge.title': '当前规范版本',
	'footer.nav': '站点链接',
	'footer.protocol': '协议',
	'footer.docs': '文档',
	'footer.project': '项目',
	'footer.spec': '规范源码：GitHub（kitharness/kitharness）',
	'footer.ref': '参考实现：Kition（developer.kition.ai）',
	'footer.disclosure': 'KHP 由 Kition 维护；参考实现也出自 Kition。',
	'footer.licence': '规范文本按 Apache License 2.0 授权。',
	'footer.notice': '文中提到的所有产品名称、标志和品牌均归其各自所有者所有。',
	'footer.source': '规范页面复制自 kitharness/kitharness 的提交',
	'copy': '复制',
	'copied': '已复制',
	'copy.label': '复制代码',
	'replay.play': '播放',
	'replay.pause': '暂停',
	'replay.back': '上一步',
	'replay.forward': '下一步',
	'replay.restart': '从头播放',
	'replay.step': '第',
	'replay.of': '/',
	'replay.log': '调用记录',
	'replay.preview': '预览',
	'replay.scripted': '脚本驱动，没有模型',
	'replay.recording': '录制',
	'replay.illustration': '示意',
	'replay.recorded': '录制于',
	'replay.kit': 'kit',
	'replay.commit': '提交',
	'replay.source': '源码',
	'replay.illustrationNote': '根据规范里的完整例子绘制的示意，不是录制。',
	'replay.rolledBack': '已撤回',
	'replay.changed': '已修改',
	'replay.noDiagnostics': '没有诊断',
	'replay.found': '找到',
	'replay.document': 'kit 报告的文档内容',
	'replay.previewNote': '按 kit 的 inspect 结果绘制；这个 basic kit 不渲染图片。',
	'replay.previewFrom': '预览来自第 {n} 步',
	'replay.builtFromSource': 'kit 是按这个提交从公开仓库构建的。',
	'replay.renderedByKit': '图片是会话中 kit 自己渲染的预览。',
	'tag.measured': '测量',
	'tag.derived': '推导',
	'tag.conjecture': '推测',
	'tag.demo': '演示',
	'tag.example': '例子',
	'tag.illustration': '示意',
	'tag.measured.title': '评测里测得的结果',
	'tag.derived.title': '由规范或已测结果推出',
	'tag.conjecture.title': '预期如此，尚未测试',
	'tag.demo.title': '按协议规则在页面里算出，不是实验数据',
	'tag.example.title': '一次录制的会话；是例子，不是统计',
	'tag.illustration.title': '为说明而画，不是录制',
	'flow.title': '一次调用经过 KHP',
	'flow.person': '人',
	'flow.agent': 'Agent harness',
	'flow.kit': 'Kit',
	'flow.file': '文件',
};

export function t(lang: Lang, key: UIKey): string {
	return (lang === 'zh-cn' ? zh[key] : undefined) ?? en[key] ?? key;
}

/** Choose a string for the page's language from an inline pair. */
export function pick<T>(lang: Lang, value: { en: T; 'zh-cn': T }): T {
	return value[lang] ?? value.en;
}

/** A root-relative site path in the page's language: href(lang, '/why/') -> '/zh-cn/why/'. */
export const href = localePath;

/** The spec version as recorded in src/data/spec-source.json, never hard-coded. */
export const specVersion: string = spec.version;
/** The protocol month and the optional draft label. */
export const specVersionParts: string[] = spec.version.split(/,\s*/);
export const specCommit: string = spec.commit;
export const specDate: string = spec.date;

/** The top bar's links, in order. `docs` is the dropdown. */
export const topNav = [
	{ key: 'nav.why', path: '/why/' },
	{ key: 'nav.innovations', path: '/innovations/' },
	{ key: 'nav.cases', path: '/cases/' },
	{ key: 'nav.docs', path: null },
	{ key: 'nav.spec', path: '/spec/' },
	{ key: 'nav.updates', path: '/updates/' },
] as const satisfies readonly { key: UIKey; path: string | null }[];

export const docsNav = [
	{ key: 'nav.connect', desc: 'nav.connect.desc', path: '/connect/' },
	{ key: 'nav.implement', desc: 'nav.implement.desc', path: '/implement/' },
	{ key: 'nav.conformance', desc: 'nav.conformance.desc', path: '/conformance/' },
] as const satisfies readonly { key: UIKey; desc: UIKey; path: string }[];
