function Header() {
  return (
    <header className="flex items-center justify-between px-8 py-4 bg-white sticky top-0 z-50 shadow-sm">
      {/* Logo Section */}
      <div className="flex items-center gap-2">
        <div className="w-8 h-8 bg-slate-200 rounded flex items-center justify-center">
          {/* Placeholder for the shield/building icon in your image */}
          <span className="text-blue-900 font-bold text-xs">PI</span>
        </div>
        <div className="font-bold text-slate-800 leading-tight tracking-tight uppercase text-sm">
          Prop-Junction
        </div>
      </div>

      {/* Navigation */}
      <nav className="hidden md:flex items-center gap-8">
        <a href="#" className="text-slate-600 hover:text-blue-700 font-medium transition-colors">Services</a>
        <a href="#" className="text-slate-600 hover:text-blue-700 font-medium transition-colors">Pricing</a>
      </nav>

      {/* CTA Button */}
      <button className="bg-[#2B458D] text-white px-5 py-2 rounded-md font-medium text-sm hover:bg-blue-800 transition-shadow shadow-md">
        Get Property Assessment
      </button>
    </header>
  );
}

export default Header;