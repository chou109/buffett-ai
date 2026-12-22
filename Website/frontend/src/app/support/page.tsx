import type { Metadata } from "next";
import { LegalPage, Section, SUPPORT_EMAIL } from "../legal";

export const metadata: Metadata = {
  title: "支持与反馈 · Buffett AI",
  description: "Buffett AI App 支持页面",
};

export default function SupportPage() {
  return (
    <LegalPage title="支持与反馈" eyebrow="BUFFETT AI · SUPPORT">
      <p>如果你在使用 Buffett AI App 或网站时遇到问题，请通过以下方式联系我们。</p>

      <Section title="支持邮箱">
        <p><a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a></p>
        <p>建议在邮件中提供设备型号、iOS 版本、App 版本、问题发生时间和复现步骤。请不要发送 API Key、密码、Apple 交易凭证原文或未脱敏的个人资料。</p>
      </Section>

      <Section title="常见问题">
        <ul>
          <li>如果首页无法加载，请检查网络连接并稍后重试。</li>
          <li>如果公司搜索无结果，请尝试使用证券代码或英文名称。</li>
          <li>如果文件导入失败，请确认文件为 PDF、TXT、MD 或 CSV，且不超过 20 MB。</li>
          <li>研究结果仅供信息参考，重要数据请回到原始公告和财报核对。</li>
        </ul>
      </Section>

      <Section title="服务网站">
        <p><a href="https://macmini.blog">https://macmini.blog</a></p>
      </Section>
    </LegalPage>
  );
}
