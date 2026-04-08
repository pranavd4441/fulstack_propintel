function Footer() {
  return (
    <footer className="bg-[#0A1120] text-white pt-16 pb-8 px-8">
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-12 mb-16">
          
          {/* Column 1: Brand & Social */}
          <div className="space-y-6">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-slate-700 rounded flex items-center justify-center">
                 <span className="text-[10px] font-bold">PI</span>
              </div>
              <div className="font-bold leading-tight uppercase text-sm tracking-tighter">
                Prop-Intel
              </div>
            </div>
            <p className="text-slate-400 text-sm leading-relaxed max-w-xs">
              Property Risk Advisor is Mumbai's premier due diligence service, safeguarding real estate investments through expert-led verification.
            </p>
            <div className="flex gap-4">
              {['facebook', 'twitter', 'linkedin', 'instagram'].map((platform) => (
                <div key={platform} className="w-8 h-8 rounded-full border border-slate-700 flex items-center justify-center text-slate-400 hover:text-white hover:border-white cursor-pointer transition-all">
                  <span className="text-xs">
                    {platform === 'facebook' && 'f'}
                    {platform === 'twitter' && 't'}
                    {platform === 'linkedin' && 'in'}
                    {platform === 'instagram' && 'ig'}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Column 2: Quick Links */}
          <div>
            <h4 className="font-bold text-lg mb-6">Quick Links</h4>
            <ul className="space-y-4 text-slate-400 text-sm">
              <li><a href="#" className="hover:text-white transition-colors">Home</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Services</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Pricing</a></li>
              <li><a href="#" className="hover:text-white transition-colors">About Us</a></li>
              <li><a href="#" className="hover:text-white transition-colors">Contact</a></li>
            </ul>
          </div>

          {/* Column 3: Contact Us */}
          <div>
            <h4 className="font-bold text-lg mb-6">Contact Us</h4>
            <div className="space-y-6">
              <div className="flex gap-4 items-start text-slate-400 text-sm">
                <div className="bg-slate-800/50 p-2 rounded">📍</div>
                <p>B-1404, Keytech Park, Opp S.V Road, Behind Goodluck Hotel, Oshiwara Jogeshwari West, Mumbai-400102 (India)</p>
              </div>
              <div className="flex gap-4 items-start text-slate-400 text-sm">
                <div className="bg-slate-800/50 p-2 rounded">📞</div>
                <div>
                  <p className="text-white font-medium">+91 88799 22777</p>
                  <p className="text-xs">Mon - Sat, 10am - 7pm</p>
                </div>
              </div>
              <div className="flex gap-4 items-start text-slate-400 text-sm">
                <div className="bg-slate-800/50 p-2 rounded">✉️</div>
                <p>info@propertyriskadvisor.com</p>
              </div>
            </div>
          </div>

        </div>

        {/* Bottom Bar */}
        <div className="pt-8 border-t border-slate-800 flex flex-col md:flex-row justify-between items-center gap-4 text-[12px] text-slate-500">
          <p>© 2026 Earnestroi Global LLP. All rights reserved.</p>
          <div className="flex gap-6">
            <a href="#" className="hover:text-white">Privacy Policy</a>
            <a href="#" className="hover:text-white">Terms of Service</a>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default Footer;