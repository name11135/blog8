import type { AnnouncementConfig } from "../types/announcementConfig";

export const announcementConfig: AnnouncementConfig = {
	// 公告栏标题（可与左上角 Profile 卡片形成互补）
	title: "写在前面",

	// 公告内容
	content: "欢迎来到 BLOG 8。工程知识库已上线，1,100 多篇文档可在知识库浏览。",

	// 是否允许用户关闭公告
	closable: true,

	link: {
		// 启用链接
		enable: true,
		// 链接文本
		text: "进入知识库",
		// 链接 URL
		url: "/os/",
		// 内部链接
		external: false,
	},
};
