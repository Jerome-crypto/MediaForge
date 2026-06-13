import { useState } from "react";
import { NavigateFn } from "../App";
import {
  User, Building2, Globe, Moon, Sun, LogOut,
  ChevronRight, Shield, HardDrive, Bell
} from "lucide-react";

interface Props { navigate: NavigateFn; }

export function ProfileScreen({ navigate }: Props) {
  const [darkMode, setDarkMode] = useState(false);
  const [lang, setLang] = useState("English");
  const storageUsed = 4.2;
  const storageTotal = 10;
  const storagePct = (storageUsed / storageTotal) * 100;

  const menuSections = [
    {
      title: "Account",
      items: [
        { icon: User, label: "Edit Profile", sub: "Jerome Mwangi" },
        { icon: Building2, label: "Organization", sub: "Hope Foundation · NGO" },
        { icon: Shield, label: "Security", sub: "Password & 2FA" },
      ]
    },
    {
      title: "Preferences",
      items: [
        { icon: Bell, label: "Notifications", sub: "All alerts enabled" },
        { icon: Globe, label: "Language", sub: lang },
      ]
    },
  ];

  return (
    <div className="flex flex-col h-full" style={{ fontFamily: "'Inter', sans-serif", background: "#F8FAFC" }}>
      {/* Header */}
      <div className="bg-white border-b border-border px-4 pt-5 pb-5">
        <h1 style={{ fontWeight: 700, fontSize: "20px", color: "#0F172A", marginBottom: "16px" }}>Profile</h1>

        {/* Avatar + info */}
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl flex items-center justify-center text-white shrink-0" style={{ background: "#15803D", fontSize: "22px", fontWeight: 700 }}>
            JM
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: "17px", color: "#0F172A" }}>Jerome Mwangi</div>
            <div style={{ fontSize: "13px", color: "#64748B", marginTop: "2px" }}>jerome@hopefoundation.org</div>
            <span className="inline-flex items-center mt-2 px-2.5 py-0.5 rounded-full" style={{ background: "#F0FDF4", color: "#15803D", fontSize: "11px", fontWeight: 600 }}>
              NGO Account
            </span>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-5">

        {/* Storage */}
        <div className="rounded-2xl p-4 mb-5" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
          <div className="flex items-center gap-2 mb-3">
            <HardDrive size={16} style={{ color: "#64748B" }} />
            <span style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Storage</span>
            <span className="ml-auto" style={{ fontSize: "12px", color: "#64748B" }}>{storageUsed} GB / {storageTotal} GB</span>
          </div>
          <div className="w-full h-2.5 rounded-full" style={{ background: "#F1F5F9" }}>
            <div className="h-2.5 rounded-full transition-all" style={{ width: `${storagePct}%`, background: storagePct > 80 ? "#EF4444" : "#15803D" }} />
          </div>
          <div className="flex justify-between mt-2">
            <span style={{ fontSize: "11px", color: "#94A3B8" }}>{storageUsed} GB used</span>
            <span style={{ fontSize: "11px", color: "#94A3B8" }}>{(storageTotal - storageUsed).toFixed(1)} GB free</span>
          </div>
        </div>

        {/* Theme Toggle */}
        <div className="rounded-2xl p-4 mb-5 flex items-center justify-between" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
          <div className="flex items-center gap-3">
            {darkMode ? <Moon size={18} style={{ color: "#334155" }} /> : <Sun size={18} style={{ color: "#D97706" }} />}
            <div>
              <div style={{ fontWeight: 600, fontSize: "13px", color: "#0F172A" }}>Appearance</div>
              <div style={{ fontSize: "11px", color: "#64748B" }}>{darkMode ? "Dark mode" : "Light mode"}</div>
            </div>
          </div>
          <button
            onClick={() => setDarkMode(d => !d)}
            className="w-12 h-6 rounded-full relative transition-all"
            style={{ background: darkMode ? "#15803D" : "#CBD5E1" }}
          >
            <div
              className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all"
              style={{ left: darkMode ? "calc(100% - 22px)" : "2px" }}
            />
          </button>
        </div>

        {/* Menu Sections */}
        {menuSections.map(section => (
          <div key={section.title} className="mb-5">
            <div style={{ fontSize: "11px", fontWeight: 600, color: "#94A3B8", marginBottom: "8px", letterSpacing: "0.05em" }}>
              {section.title.toUpperCase()}
            </div>
            <div className="rounded-2xl overflow-hidden" style={{ background: "white", border: "1.5px solid #E2E8F0" }}>
              {section.items.map((item, i) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.label}
                    className="w-full flex items-center gap-3 px-4 py-3.5 text-left transition-all hover:bg-muted"
                    style={{ borderBottom: i < section.items.length - 1 ? "1px solid #F1F5F9" : "none" }}
                  >
                    <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: "#F8FAFC" }}>
                      <Icon size={15} style={{ color: "#64748B" }} />
                    </div>
                    <div className="flex-1">
                      <div style={{ fontSize: "13px", fontWeight: 500, color: "#0F172A" }}>{item.label}</div>
                      <div style={{ fontSize: "11px", color: "#94A3B8" }}>{item.sub}</div>
                    </div>
                    <ChevronRight size={15} style={{ color: "#CBD5E1" }} />
                  </button>
                );
              })}
            </div>
          </div>
        ))}

        {/* Language */}
        <div className="mb-5">
          <div style={{ fontSize: "11px", fontWeight: 600, color: "#94A3B8", marginBottom: "8px", letterSpacing: "0.05em" }}>LANGUAGE</div>
          <div className="flex gap-2 flex-wrap">
            {["English", "Swahili", "French", "Arabic"].map(l => (
              <button
                key={l}
                onClick={() => setLang(l)}
                className="px-4 py-2 rounded-xl transition-all"
                style={{
                  background: lang === l ? "#15803D" : "white",
                  color: lang === l ? "white" : "#64748B",
                  border: lang === l ? "none" : "1.5px solid #E2E8F0",
                  fontSize: "13px", fontWeight: 500
                }}
              >
                {l}
              </button>
            ))}
          </div>
        </div>

        {/* Sign Out */}
        <button
          onClick={() => navigate("welcome")}
          className="w-full flex items-center justify-center gap-2 py-4 rounded-2xl transition-all"
          style={{ background: "white", border: "1.5px solid #FCA5A5", color: "#EF4444", fontSize: "14px", fontWeight: 600 }}
        >
          <LogOut size={16} />
          Sign Out
        </button>

        <p className="text-center mt-6" style={{ fontSize: "11px", color: "#CBD5E1" }}>
          MediaForge v1.0.0 · Upload Once. Create Everywhere.
        </p>
      </div>
    </div>
  );
}
