(() => {
  const csvLabels = {
    name: "昵称", followers: "粉丝数", avgViews: "平均播放", medianViews: "中位播放",
    viewFollowerRatio: "播放粉丝比", engagementRate: "互动率", status: "状态",
    pinned: "置顶", quoteJpy: "报价", shippingAddress: "收货地址", recipientName: "收货人",
    postalCode: "邮编", phoneNumber: "手机号", tags: "标签", niche: "赛道",
    notes: "备注", followUpDate: "跟进日期", email: "邮箱", contactHistory: "联系历史",
    avatarUrl: "头像", instagramUrl: "主页", tiktokUrl: "主页", partnershipStage: "合作阶段",
  };

  function describeCsvChange(row) {
    if (!Array.isArray(row.changes) || !["update", "duplicate", "duplicate_csv"].includes(row.action)) return "";
    const names = row.changes.map((key) => csvLabels[key] || key);
    return names.length ? `更新：${names.slice(0, 6).join("、")}${names.length > 6 ? `等 ${names.length} 项` : ""}` : "保留现有字段";
  }

  function queueDm(row) {
    return row?.approvedDm || row?.drafts?.dm || "";
  }

  function bindApprovedDm({ api, reload, toast, getCandidate, getDraft, canApprove, isSample = () => false }) {
    const save = document.getElementById("approve-dm-btn");
    const clear = document.getElementById("clear-approved-dm-btn");
    const status = document.getElementById("approved-dm-status");
    let busy = false;

    function render(row = getCandidate()) {
      const sample = isSample();
      save.disabled = busy || !row || sample || !canApprove() || !getDraft().trim();
      clear.hidden = !row?.approvedDm;
      clear.disabled = busy || clear.hidden;
      status.textContent = sample ? "导入真实候选后，可保存队列 DM。"
        : row?.approvedDm ? "队列使用已审核 DM" : "队列使用默认 DM";
    }

    async function write(value) {
      const row = getCandidate();
      if (!row || busy || isSample()) return;
      busy = true;
      render();
      try {
        const result = await api("/candidates/approved-dm", {
          method: "POST", body: JSON.stringify({ id: row.id, text: value }),
        });
        if (!result.ok) throw new Error(result.error || "保存失败");
        row.approvedDm = result.approvedDm;
        await reload({ silent: true });
        toast(value ? "已保存为队列 DM" : "队列已恢复默认 DM");
      } catch (error) {
        toast(`队列 DM 更新失败：${error.message}`);
      } finally {
        busy = false;
        render();
      }
    }

    save.addEventListener("click", () => {
      const value = getDraft().trim();
      if (canApprove() && value) void write(value);
    });
    clear.addEventListener("click", () => void write(""));
    return { render };
  }

  window.OutreachTools = { describeCsvChange, queueDm, bindApprovedDm };
})();
