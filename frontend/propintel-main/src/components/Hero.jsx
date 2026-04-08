import React, { useState } from 'react';
import DemoForm from './DemoForm';

function Hero() {
  // Use state to toggle the form instead of navigate
  const [showDemo, setShowDemo] = useState(false);

  return (
    <section className="relative min-h-[80vh] flex items-center bg-[#F8FAFC] overflow-hidden px-8 py-16">
      {/* Background soft blur effect */}
      <div className="absolute top-0 right-0 w-1/2 h-full opacity-10 pointer-events-none">
        <div className="absolute top-[-10%] right-[-10%] w-[500px] h-[500px] bg-blue-400 rounded-full blur-[120px]"></div>
      </div>

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-12 items-center relative z-10">
        
        {/* Left Content: Toggles between Headlines and Form */}
        <div className="space-y-6">
          {!showDemo ? (
            <div className="animate-in fade-in duration-700">
              <h1 className="text-5xl lg:text-6xl font-serif text-slate-900 leading-[1.1]">
                Structured <span className="text-blue-600 italic">Land Risk</span> Intelligence System
              </h1>
              
              <p className="text-lg text-slate-500 max-w-lg leading-relaxed">
                Protect your investment with verified property documents, legal due diligence, and expert insights — all in one place.
              </p>

              <button 
                className="bg-[#2B458D] text-white px-8 py-4 rounded-lg font-semibold text-lg shadow-lg hover:bg-blue-800 transition-all flex items-center gap-2" 
                onClick={() => setShowDemo(true)}
              >
                Try Demo
              </button>
            </div>
          ) : (
            <DemoForm onClose={() => setShowDemo(false)} />
          )}
        </div>

        {/* Right Content */}
        <div className="flex justify-center items-center">
          <div className="relative w-full max-w-md">
             <img 
               src="/PropIntel.png" 
               alt="Property Risk Analysis Illustration" 
               className={`w-full h-auto drop-shadow-2xl transition-all duration-700 ${showDemo ? 'opacity-20 blur-sm scale-95' : 'opacity-100'}`}
             />
          </div>
        </div>
      </div>

      {/* Floating Help Button */}
      <div className="fixed bottom-6 right-6 z-50">
        <button className="bg-[#2B458D] text-white px-4 py-2 rounded-full flex items-center gap-2 shadow-xl hover:scale-105 transition-transform">
          <span className="text-lg">💬</span>
          <span className="font-medium">Need Help?</span>
        </button>
      </div>
    </section>
  );
}

export default Hero;