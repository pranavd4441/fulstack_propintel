function Pricing() {
  const plans = [
    {
      title: "Loan Document Pack",
      price: "7,499",
      originalPrice: "22,407",
      desc: "Support with loan documentation and process",
      features: ["Bank Coordination", "Document Prep", "Fast Processing"],
      borderColor: "border-t-blue-600",
      isPopular: true,
      buttonVariant: "bg-indigo-600 text-white"
    },
    {
      title: "Maharashtra Certified Pack",
      price: "1,999",
      originalPrice: "5,997",
      desc: "Comprehensive property analysis report",
      features: ["Legal Analysis", "Local Compliance", "Detailed Report"],
      borderColor: "border-t-teal-500",
    },
    {
      title: "Title Check Document Pack",
      price: "5,499",
      originalPrice: "16,497",
      desc: "Expert guidance throughout the buying process",
      features: ["Ownership History", "Encumbrance Check", "Expert Review"],
      borderColor: "border-t-orange-500",
    },
    {
      title: "Survey Verification Pack",
      price: "3,499",
      originalPrice: "10,497",
      desc: "Physical property inspection and verification",
      features: ["Site Visit", "Boundary Verification", "Area Measurement"],
      borderColor: "border-t-purple-600",
    },
    {
      title: "Builder Due Diligence",
      price: "5,990",
      originalPrice: "17,970",
      desc: "Mutation + Khata Transfer Assistance",
      features: ["Developer Background", "Project Approval", "RERA Check"],
      borderColor: "border-t-red-500",
    },
    {
      title: "Litigation Assessment",
      price: "4,499",
      originalPrice: "13,497",
      desc: "Detailed market valuation assessment",
      features: ["Court Records", "Dispute Check", "Risk Analysis"],
      borderColor: "border-t-purple-500",
    },
    {
      title: "NRI Management Pack",
      price: "9,999",
      originalPrice: "29,997",
      desc: "Comprehensive property management for NRIs",
      features: ["Remote Management", "Tenant Handling", "Maintenance"],
      borderColor: "border-t-sky-500",
      isPopular: true,
      buttonVariant: "bg-blue-500 text-white"
    },
    {
      title: "Custom Verification",
      price: "Contact Us",
      desc: "Tailored verification services to meet your needs",
      features: ["Tailored Scope", "Flexible Pricing", "Dedicated Manager"],
      borderColor: "border-t-slate-800",
    }
  ];

  return (
    <section className="py-20 bg-slate-50">
      <div className="max-w-7xl mx-auto px-6">
        {/* Header */}
        <div className="text-center mb-16">
          <p className="text-blue-600 font-bold tracking-widest text-[10px] uppercase mb-2">Transparent Pricing</p>
          <h2 className="text-4xl font-serif text-slate-900 mb-4">
            Choose Your <span className="text-blue-600">Verification Plan</span>
          </h2>
          <p className="text-slate-500 max-w-2xl mx-auto text-sm">
            Protect your property investment with our comprehensive verification packages designed for every need.
          </p>
        </div>

        {/* Pricing Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {plans.map((plan, index) => (
            <div 
              key={index} 
              className={`relative bg-white border border-slate-100 border-t-4 ${plan.borderColor} rounded-xl p-6 shadow-sm flex flex-col`}
            >
              {plan.isPopular && (
                <div className="absolute top-2 right-2 bg-blue-900 text-white text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-tighter">
                  Popular
                </div>
              )}

              {/* Title & Icon Placeholder */}
              <div className="mb-4">
                <div className="w-10 h-10 border border-slate-200 rounded-lg flex items-center justify-center mb-3">
                  <span className="text-slate-600">⚡</span>
                </div>
                <h3 className="font-bold text-slate-900 text-sm h-10 leading-tight">{plan.title}</h3>
              </div>

              {/* Pricing */}
              <div className="mb-4">
                <div className="flex items-baseline gap-2">
                  <span className="text-xl font-bold text-slate-900">
                    {plan.price !== "Contact Us" ? `₹${plan.price}` : plan.price}
                  </span>
                  {plan.originalPrice && (
                    <span className="text-xs text-slate-400 line-through">₹{plan.originalPrice}</span>
                  )}
                </div>
                <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">{plan.desc}</p>
              </div>

              {/* Features */}
              <ul className="space-y-2 mb-8 flex-grow">
                {plan.features.map((feature, i) => (
                  <li key={i} className="flex items-center gap-2 text-[12px] text-slate-600">
                    <div className="w-4 h-4 rounded-full bg-green-50 flex items-center justify-center shrink-0">
                      <svg className="w-2.5 h-2.5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    {feature}
                  </li>
                ))}
              </ul>

              {/* Button */}
              <button className={`w-full py-2 rounded-lg text-xs font-bold border transition-all ${plan.buttonVariant || 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'}`}>
                View Details →
              </button>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default Pricing;