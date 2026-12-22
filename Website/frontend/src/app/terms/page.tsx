import type { Metadata } from "next";
import { LegalPage, Section, SUPPORT_EMAIL } from "../legal";

export const metadata: Metadata = {
  title: "服务条款 · Buffett AI",
  description: "Buffett AI 服务条款",
};

export default function TermsPage() {
  return (
    <LegalPage title="服务条款" eyebrow="BUFFETT AI · TERMS">
      <p>生效日期：2026 年 12 月 22 日</p>
      <p>使用 Buffett AI 网站或 iOS App，即表示你同意遵守本条款。如果你不同意，请停止使用本服务。</p>

      <Section title="服务内容">
        <p>Buffett AI 提供公开资料检索、研究整理、估值推导、文件研读和研究记录功能。服务内容用于信息整理和独立研究，不构成证券、投资、税务或法律建议，也不提供交易执行服务。</p>
      </Section>

      <Section title="资料和研究结果">
        <p>研究结果依赖公开来源、数据可用性和模型处理。结果可能存在延迟、缺失或错误。你应当独立核实原始资料，并自行承担投资决策和使用研究结果的风险。</p>
      </Section>

      <Section title="用户提交内容">
        <p>你只能上传拥有合法处理权的文件和内容。你应确保提交内容不侵犯他人知识产权、隐私权或其他合法权益。你授权我们在提供文件提取、研究和问答功能所需范围内处理这些内容。</p>
      </Section>

      <Section title="禁止行为">
        <ul>
          <li>尝试绕过访问控制、干扰服务或批量滥用接口。</li>
          <li>上传恶意程序、违法内容或无权处理的资料。</li>
          <li>将研究结果冒充确定性投资建议、专业资质意见或他人观点。</li>
          <li>使用服务从事违反适用法律法规的活动。</li>
        </ul>
      </Section>

      <Section title="服务可用性和变更">
        <p>我们会尽力保持服务可用，但无法保证服务始终不中断、无错误或适用于所有地区。我们可能更新、暂停或调整功能，并会根据需要更新本条款。</p>
      </Section>

      <Section title="联系我们">
        <p>如需反馈或报告问题，请联系 {SUPPORT_EMAIL}。</p>
      </Section>
    </LegalPage>
  );
}
