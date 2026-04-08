function Risks() {
  const riskFactors = [
    {
      title: "Forged Records & Documentation Fraud",
      desc: "Falsified property documents, manipulated sale deeds, and counterfeit registrations that appear legitimate in surface-level checks.",
      status: "CRITICAL",
      statusColor: "text-red-500 bg-red-50",
      icon: "📄",
    },
    {
      title: "Hidden Tenancy & Occupancy Conflicts",
      desc: "Undisclosed tenants with protected rights, unauthorized occupants, and rental agreements that survive property transfers.",
      status: "HIGH",
      statusColor: "text-orange-500 bg-orange-50",
      icon: "👥",
    },
    {
      title: "Redevelopment Notices & Society Disputes",
      desc: "Pending redevelopment proceedings, unresolved society litigation, and structural compliance orders that freeze transactions.",
      status: "CRITICAL",
      statusColor: "text-red-500 bg-red-50",
      icon: "🏢",
    },
    {
      title: "FSI/TDR Ambiguity & Regulatory Gaps",
      desc: "Unclear development rights, disputed Floor Space Index claims, and unexploited TDR that complicate future construction.",
      status: "MODERATE",
      statusColor: "text-yellow-600 bg-yellow-50",
      icon: "📜",
    },
    {
      title: "Long-Range Title Chain Defects",
      desc: "Historical ownership gaps, unresolved inheritance claims, and dormant liens from decades-old transactions.",
      status: "HIGH",
      statusColor: "text-orange-500 bg-orange-50",
      icon: "⚠️",
    },
    {
      title: "Infrastructure Impact Zones",
      desc: "Unreported metro corridor acquisitions, planned road widenings, and coastal regulation zone violations.",
      status: "MODERATE",
      statusColor: "text-yellow-600 bg-yellow-50",
      icon: "🗺️",
    },
  ];

  return (
    <section className="py-20 bg-white">
      <div className="max-w-7xl mx-auto px-6">
        {/* Section Header */}
        <div className="text-center mb-16">
          <p className="text-red-500 font-bold tracking-widest text-xs uppercase mb-3">
            Critical Risk Factors
          </p>
          <h2 className="text-4xl md:text-5xl font-serif text-slate-900 mb-6">
            Is Your Property <span className="text-red-500">At Risk?</span>
          </h2>
          <p className="text-slate-500 max-w-2xl mx-auto text-lg">
            Mumbai's market hides critical risks. We uncover them before they become liabilities.
          </p>
        </div>

        {/* Risk Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {riskFactors.map((risk, index) => (
            <div 
              key={index} 
              className="relative p-8 border border-slate-100 rounded-2xl bg-white shadow-sm hover:shadow-md transition-shadow"
            >
              {/* Status Badge */}
              <div className={`absolute top-4 right-4 px-3 py-1 rounded-full text-[10px] font-bold tracking-tighter ${risk.statusColor}`}>
                {risk.status}
              </div>

              {/* Icon & Title */}
              <div className="mb-4 text-2xl opacity-80">{risk.icon}</div>
              <h3 className="text-xl font-bold text-slate-900 mb-3 leading-tight">
                {risk.title}
              </h3>

              {/* Description */}
              <p className="text-slate-500 text-sm leading-relaxed">
                {risk.desc}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default Risks;