function HowItWorks() {
  const steps = [
    {
      id: "01",
      title: "Submit Request",
      desc: "Upload your property documents securely through our encrypted portal.",
      color: "bg-blue-50 text-blue-600",
      icon: (
        <svg xmlns="http://www.w3.org/2000/svg" className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="box-arrow-up" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
        </svg>
      ),
    },
    {
      id: "02",
      title: "Rule Based Analysis",
      desc: "Our legal team conducts a 42-point check across 30 years of history.",
      color: "bg-purple-50 text-purple-600",
      icon: (
        <svg xmlns="http://www.w3.org/2000/svg" className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      ),
    },
    {
      id: "03",
      title: "Detailed Report",
      desc: "Receive a comprehensive risk assessment report with clear actionable insights.",
      color: "bg-green-50 text-green-600",
      icon: (
        <svg xmlns="http://www.w3.org/2000/svg" className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
      ),
    },
  ];

  return (
    <section className="py-24 bg-white">
      <div className="max-w-7xl mx-auto px-8">
        {/* Header Section */}
        <div className="text-center mb-20">
          <span className="text-blue-600 font-bold tracking-widest text-xs uppercase">How It Works</span>
          <h2 className="text-4xl md:text-5xl font-serif text-slate-900 mt-4 mb-6">
            Seamless Verification <span className="text-blue-600">Process</span>
          </h2>
          <p className="text-slate-500 max-w-2xl mx-auto text-lg leading-relaxed">
            A simplified, transparent journey from document submission to comprehensive legal clarity.
          </p>
        </div>

        {/* Steps Timeline & Cards */}
        <div className="relative">
          {/* Connector Line (Desktop) */}
          <div className="hidden lg:block absolute top-12 left-0 w-full h-[2px] bg-slate-100 z-0"></div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative z-10">
            {steps.map((step) => (
              <div key={step.id} className="flex flex-col items-center group">
                {/* Icon Circle */}
                <div className="relative mb-8">
                    <div className={`w-24 h-24 rounded-2xl ${step.color} flex items-center justify-center shadow-sm group-hover:shadow-md transition-shadow`}>
                        {step.icon}
                    </div>
                    {/* Badge Number */}
                    <div className="absolute -top-2 -right-2 w-8 h-8 bg-white border border-slate-100 rounded-full flex items-center justify-center text-xs font-bold text-slate-400 shadow-sm">
                        {step.id}
                    </div>
                </div>

                {/* Content Card */}
                <div className="bg-white border border-slate-50 rounded-2xl p-8 text-center shadow-sm hover:shadow-xl transition-all duration-300 transform group-hover:-translate-y-1 w-full">
                  <h3 className="text-xl font-bold text-slate-900 mb-3">{step.title}</h3>
                  <p className="text-slate-500 leading-relaxed text-sm">
                    {step.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default HowItWorks;