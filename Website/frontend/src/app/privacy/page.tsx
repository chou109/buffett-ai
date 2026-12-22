import type { Metadata } from "next";
import { LegalPage, Section, SUPPORT_EMAIL } from "../legal";

export const metadata: Metadata = {
  title: "隐私政策 · Buffett AI",
  description: "Buffett AI 隐私政策",
};

export default function PrivacyPage() {
  return (
    <LegalPage title="隐私政策" eyebrow="BUFFETT AI · PRIVACY">
      <p>生效日期：2026 年 12 月 22 日</p>
      <p>Buffett AI 是一款用于整理公开资料、生成研究报告、展示估值推导和记录研究判断的工具。本政策说明 Buffett AI 网站和 iOS App 如何处理信息。</p>

      <Section title="我们处理的信息">
        <ul>
          <li>研究请求，包括公司名称、证券代码、研究问题和估值假设。</li>
          <li>你主动导入的 PDF、TXT、MD 或 CSV 文件，以及从文件中提取的文字。</li>
          <li>你主动保存的研究判断、备注、自选公司和历史报告。</li>
          <li>为保证服务稳定性产生的请求时间、错误信息和基础技术日志。</li>
        </ul>
        <p>当前版本不要求创建账号，也不用于广告追踪。我们不会出售个人信息。</p>
      </Section>

      <Section title="研究资料如何处理">
        <p>研究请求会发送到 Buffett AI 服务器。服务器会按请求访问公开数据来源并生成研究结果。启用 DeepSeek 模型时，必要的提问、相关研究上下文和你选择的文件文字摘录可能发送给 DeepSeek 以生成回答。请只上传你有权处理的资料。</p>
      </Section>

      <Section title="保存、删除和安全">
        <p>研究记录和上传文件可能保存在服务器中，以便显示历史报告和继续追问。我们会采取访问控制、HTTPS 和服务器密钥隔离等措施保护服务。你可以通过 {SUPPORT_EMAIL} 申请删除与研究请求相关的记录，我们会核实请求后处理。</p>
      </Section>

      <Section title="第三方服务和公开来源">
        <p>服务可能访问 SEC、交易所、公司公告、公开行情和其他公开资料来源。第三方服务有各自的隐私政策和使用规则。Apple 负责处理 App Store 内的付款信息，Buffett AI 不接触完整银行卡信息。</p>
      </Section>

      <Section title="政策更新和联系我们">
        <p>我们可能根据功能、数据处理方式或法律要求更新本政策。更新后会在本页面公布新的生效日期。如有隐私问题，请联系 {SUPPORT_EMAIL}。</p>
      </Section>
    </LegalPage>
  );
}
