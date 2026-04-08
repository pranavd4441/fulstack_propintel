import React, { useState } from 'react';

function DocumentRepository() {
  const [activeTab, setActiveTab] = useState('All Documents');

  const tabs = ['All Documents', 'CC/EC Documents', 'Property/Land Maps', 'Tax Receipts'];

  const documents = [
    { title: "Title Deed", sub: "मालकीहक्क दस्तऐवज", img: "https://placehold.co/300x200/png?text=Title+Deed" },
    { title: "e-Ferfar", sub: "ई-फेरफार", img: "https://placehold.co/300x200/png?text=e-Ferfar" },
    { title: "Aapli Chawadi", sub: "आपली चावडी", img: "https://placehold.co/300x200/png?text=Aapli+Chawadi" },
    { title: "Property Old Records", sub: "जुने मालमत्ता दस्तऐवज", img: "https://placehold.co/300x200/png?text=Old+Records" },
    { title: "Index 2", sub: "इंडेक्स २", img: "https://placehold.co/300x200/png?text=Index+2" },
    { title: "Mumbai Property Card", sub: "मुंबई मालमत्ता कार्ड", img: "https://placehold.co/300x200/png?text=Property+Card" },
    { title: "E-Peek Pahani", sub: "ई-पीक पाहणी", img: "https://placehold.co/300x200/png?text=E-Peek+Pahani" },
    { title: "Property Card", sub: "मालमत्ता कार्ड", img: "https://placehold.co/300x200/png?text=Property+Card" },
    { title: "7/12 Satbara", sub: "सातबारा", img: "https://placehold.co/300x200/png?text=7/12+Satbara" },
    { title: "8A Extract", sub: "८अ उतारा", img: "https://placehold.co/300x200/png?text=8A+Extract" },
    { title: "Plot Report", sub: "भूखंड अहवाल", img: "https://placehold.co/300x200/png?text=Plot+Report" },
    { title: "Pune Tax Receipt", sub: "पुणे कर रसीद", img: "https://placehold.co/300x200/png?text=Tax+Receipt" },
  ];

  return (
    <section className="py-20 bg-slate-50/50">
      <div className="max-w-7xl mx-auto px-6">
        {/* Header */}
        <div className="text-center mb-12">
          <p className="text-blue-600 font-bold tracking-widest text-[10px] uppercase mb-2">Document Repository</p>
          <h2 className="text-4xl font-serif text-slate-900 mb-4">
            Explore Documents in <span className="text-blue-600">Maharashtra</span>
          </h2>
          <p className="text-slate-500 max-w-2xl mx-auto text-sm leading-relaxed">
            Access verified property records, legal documents, and compliance insights across the state.
          </p>
        </div>

        {/* Filter Tabs */}
        <div className="flex flex-wrap justify-center gap-2 mb-12">
          <div className="bg-white p-1.5 rounded-xl shadow-sm border border-slate-100 flex gap-1">
            {tabs.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-5 py-2 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === tab 
                  ? 'bg-[#2B458D] text-white shadow-md' 
                  : 'text-slate-500 hover:bg-slate-50'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {/* Document Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {documents.map((doc, index) => (
            <div key={index} className="group bg-white rounded-2xl overflow-hidden border border-slate-100 shadow-sm hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1">
              {/* Image Container with Dotted Divider */}
              <div className="relative h-32 bg-slate-100 overflow-hidden">
                <img 
                  src={doc.img} 
                  alt={doc.title} 
                  className="w-full h-full object-cover opacity-80 group-hover:scale-110 transition-transform duration-500"
                />
                <div className="absolute bottom-0 left-0 w-full border-b-2 border-dotted border-slate-300"></div>
              </div>
              
              {/* Content */}
              <div className="p-4 bg-white">
                <h3 className="text-sm font-bold text-[#2B458D] truncate">{doc.title}</h3>
                <p className="text-[11px] text-slate-400 mt-0.5 font-medium">{doc.sub}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default DocumentRepository;