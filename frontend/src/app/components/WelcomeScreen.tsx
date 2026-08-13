import { useState } from "react";
import { NavigateFn } from "../App";
import {
  ArrowRight,
  FileText,
  Mic,
  Video,
  Image as ImageIcon,
  CheckCircle2,
  Share2,
  Radio,
  Tv,
  Layers,
  FolderOpen
} from "lucide-react";

interface Props {
  navigate: NavigateFn;
}

export function WelcomeScreen({ navigate }: Props) {
  const [activeTab, setActiveTab] = useState<"video" | "audio" | "doc" | "image">("video");
  const [activeSegment, setActiveSegment] = useState<"ngo" | "schools" | "creators" | "churches" | "businesses">("ngo");
  const [legalModal, setLegalModal] = useState<"privacy" | "terms" | null>(null);

  const mediaTabs = [
    { id: "video" as const, label: "Video Footage", icon: Video },
    { id: "audio" as const, label: "Audio & Voice", icon: Mic },
    { id: "doc" as const, label: "Documents & Notes", icon: FileText },
    { id: "image" as const, label: "Photo Collections", icon: ImageIcon },
  ];

  const workflowOutputs = {
    video: [
      { title: "Documentary Edit", desc: "Full-length 1080p formatted video", format: "16:9 Landscape", time: "4m 20s" },
      { title: "Social Video Reel", desc: "Vertical clip with auto-captions", format: "9:16 Vertical", time: "58s" },
      { title: "Audio Podcast Episode", desc: "Extracted audio track with noise reduction", format: "MP3 Audio", time: "12m 30s" },
      { title: "Social Campaign Copy", desc: "Formatted text posts for multi-platform sharing", format: "Text & Captions", time: "Instant" },
    ],
    audio: [
      { title: "Studio Podcast", desc: "Cleaned stereo audio track", format: "WAV / MP3", time: "8m 15s" },
      { title: "Subtitled Video Story", desc: "Audio overlaid with visual captions", format: "1080p MP4", time: "2m 10s" },
      { title: "Full Transcript & Notes", desc: "Structured text export with timestamps", format: "PDF / Doc", time: "Instant" },
      { title: "Social Audiogram", desc: "Short waveform clip for social channels", format: "Square 1:1", time: "45s" },
    ],
    doc: [
      { title: "Audio Narration", desc: "Natural studio voiceover from document text", format: "MP3 Audio", time: "6m 00s" },
      { title: "Video Overview", desc: "Summarized video recap from report highlights", format: "1080p MP4", time: "1m 45s" },
      { title: "Formatted Article", desc: "Clean blog post and newsletter draft", format: "Markdown", time: "Instant" },
      { title: "Multi-Slide Thread", desc: "Key takeaways formatted for social feeds", format: "Text Deck", time: "Instant" },
    ],
    image: [
      { title: "Motion Story Video", desc: "Smooth pan and zoom photo slideshow", format: "4K Video", time: "1m 30s" },
      { title: "Cover Image Deck", desc: "Framed graphics for podcasts and posts", format: "PNG Pack", time: "Instant" },
      { title: "Carousel Post", desc: "Multi-slide social media presentation", format: "Instagram / LinkedIn", time: "Instant" },
      { title: "Narrated Photo Tour", desc: "Photos paired with audio commentary", format: "1080p MP4", time: "3m 10s" },
    ]
  };

  const useCases = {
    ngo: {
      title: "Non-Profits & Community Organizations",
      description: "Convert field recordings, interview notes, and project reports into engaging podcasts, donor updates, and social videos.",
      tags: ["Impact Reports", "Donor Updates", "Field Documentaries", "Grant Summaries"]
    },
    schools: {
      title: "Schools & Educational Institutions",
      description: "Turn lecture recordings, lesson plans, and research papers into narrated audiobooks, video recaps, and study materials.",
      tags: ["Course Recaps", "Research Podcasts", "Campus News", "Lecture Shorts"]
    },
    creators: {
      title: "Independent Content Creators",
      description: "Repurpose long-form video or audio recordings into multiple short clips, audiograms, transcripts, and social posts.",
      tags: ["YouTube Shorts", "TikTok Clips", "LinkedIn Articles", "Newsletter Drafts"]
    },
    churches: {
      title: "Churches & Community Groups",
      description: "Turn weekly sermon recordings and teachings into podcast episodes, video highlights, and community updates.",
      tags: ["Sermon Podcasts", "Devotional Audio", "Video Highlights", "Community Posts"]
    },
    businesses: {
      title: "Teams & Enterprise Organizations",
      description: "Transform customer webinars, product docs, and internal meetings into professional video updates and executive briefs.",
      tags: ["Case Studies", "Product Demos", "Internal Updates", "Executive Briefings"]
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-slate-800 selection:text-white">
      {/* ── Top Navigation Bar ────────────────────────────────────────────── */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-950/90 border-b border-slate-800/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate("welcome")}>
            <div className="w-8 h-8 rounded-lg bg-emerald-700 flex items-center justify-center text-white">
              <FolderOpen className="w-4 h-4" />
            </div>
            <span className="font-bold text-lg text-white tracking-tight">MediaForge</span>
          </div>

          <div className="hidden md:flex items-center gap-8 text-sm text-slate-300 font-medium">
            <a href="#workflows" className="hover:text-white transition-colors">Workflows</a>
            <a href="#features" className="hover:text-white transition-colors">Capabilities</a>
            <a href="#usecases" className="hover:text-white transition-colors">Use Cases</a>
            <a href="#howitworks" className="hover:text-white transition-colors">How It Works</a>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("signin")}
              className="px-4 py-2 rounded-lg text-sm font-medium text-slate-300 hover:text-white hover:bg-slate-900 transition-colors border border-slate-800"
            >
              Sign In
            </button>
            <button
              onClick={() => navigate("signup")}
              className="px-4 py-2 rounded-lg text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors flex items-center gap-2"
            >
              <span>Get Started</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </nav>

      {/* ── Hero Section ──────────────────────────────────────────────────── */}
      <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-xs font-medium text-slate-300 mb-6">
          <span className="w-2 h-2 rounded-full bg-emerald-500" />
          <span>Media Production & Content Repurposing Platform</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-tight mb-6">
          Turn Raw Media Into <br />
          <span className="text-emerald-500">Ready-to-Publish Content</span>
        </h1>

        <p className="text-lg text-slate-400 font-normal leading-relaxed max-w-2xl mx-auto mb-10">
          Upload video recordings, voice memos, documents, and photos. MediaForge formats them into podcasts, video clips, transcripts, and social media posts in minutes.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
          <button
            onClick={() => navigate("signup")}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors shadow-lg flex items-center justify-center gap-2"
          >
            <span>Create Free Account</span>
            <ArrowRight className="w-4 h-4" />
          </button>
          <button
            onClick={() => navigate("signin")}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-medium text-slate-300 bg-slate-900 hover:bg-slate-800 transition-colors border border-slate-800"
          >
            Sign In to Workspace
          </button>
        </div>

        {/* Clean Metrics Summary */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-6 rounded-2xl bg-slate-900/60 border border-slate-800 text-left">
          <div>
            <span className="text-xl font-bold text-white block">Video Studio</span>
            <span className="text-xs text-slate-400">Trimmer & 9:16 Shorts Crop</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Studio Voice</span>
            <span className="text-xs text-slate-400">Natural Audio Narration</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Auto Subtitles</span>
            <span className="text-xs text-slate-400">Styled Captions & Transcripts</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Direct Publish</span>
            <span className="text-xs text-slate-400">LinkedIn, X & Social Channels</span>
          </div>
        </div>
      </section>

      {/* ── Workflows Product Preview Section ─────────────────────────────── */}
      <section id="workflows" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Content Production</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            See What Your Media Turns Into
          </p>
        </div>

        <div className="rounded-2xl bg-slate-900 border border-slate-800 p-6 sm:p-8">
          {/* Media input selection tabs */}
          <div className="flex flex-wrap gap-2 mb-8 border-b border-slate-800 pb-4">
            {mediaTabs.map((tab) => {
              const Icon = tab.icon;
              const isSelected = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`px-4 py-2.5 rounded-lg text-sm font-medium flex items-center gap-2.5 transition-colors ${
                    isSelected
                      ? "bg-emerald-700 text-white"
                      : "bg-slate-950 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Workflow Outputs Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {workflowOutputs[activeTab].map((out, idx) => (
              <div
                key={idx}
                className="p-5 rounded-xl bg-slate-950 border border-slate-800 flex flex-col justify-between"
              >
                <div>
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400 bg-emerald-950 px-2 py-0.5 rounded border border-emerald-800/60 inline-block mb-3">
                    {out.format}
                  </span>
                  <h3 className="font-bold text-white text-base mb-1.5">{out.title}</h3>
                  <p className="text-xs text-slate-400 leading-relaxed mb-4">{out.desc}</p>
                </div>
                <div className="pt-3 border-t border-slate-900 flex items-center justify-between text-xs text-slate-400">
                  <span>Processing Time</span>
                  <span className="font-medium text-slate-200">{out.time}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Core Capabilities Grid ────────────────────────────────────────── */}
      <section id="features" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Platform Features</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Built for Efficient Media Management
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Video className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Automated Video & Clip Formatting</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Trim video footage, detect key scenes, and convert aspect ratios for widescreen (16:9), vertical social reels (9:16), or square feeds (1:1) with automatic subtitle burning.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">FFmpeg Video Engine</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Whisper Subtitles</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Mic className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Voice Studio & Audio Narration</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Generate clear studio narration from written scripts using embedded Kokoro and Piper TTS voice models. Preview voices and manage multi-speaker audio tracks.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Kokoro Engine</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Piper TTS</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Radio className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Podcast & Script Synthesizer</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Turn long meeting notes, reports, or field interviews into structured multi-host podcast dialogues and audio summaries ready for distribution.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Multi-Host Scripts</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Audio Export</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Share2 className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Direct Social Media Publishing</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Connect social developer accounts to schedule and publish generated video clips, audio cards, and post copy directly to LinkedIn, Twitter/X, and Instagram.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">LinkedIn OAuth</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Twitter / X</span>
            </div>
          </div>
        </div>
      </section>

      {/* ── How It Works (3 Simple Steps) ─────────────────────────────────── */}
      <section id="howitworks" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Simple Process</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            How MediaForge Works
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 01
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Upload Raw Files</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Upload your raw video clips, field audio recordings, PDF reports, or photo sets into your workspace.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 02
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Select Output Format</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Choose your target format (Podcast, Video Clip, Audio Story, or Social Post) and customize voice and aspect ratio settings.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 03
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Review & Publish</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Preview your generated 1080p video or audio tracks, download files, or publish directly to social networks.
            </p>
          </div>
        </div>
      </section>

      {/* ── Industry Use Cases ────────────────────────────────────────────── */}
      <section id="usecases" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Solutions</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Designed for Practical Workflows
          </p>
        </div>

        <div className="flex flex-wrap justify-center gap-2 mb-8">
          {(["ngo", "schools", "creators", "churches", "businesses"] as const).map((key) => (
            <button
              key={key}
              onClick={() => setActiveSegment(key)}
              className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
                activeSegment === key
                  ? "bg-emerald-700 text-white"
                  : "bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800"
              }`}
            >
              {key === "ngo" ? "NGOs & Non-Profits" : key === "schools" ? "Schools" : key === "creators" ? "Creators" : key === "churches" ? "Churches" : "Businesses"}
            </button>
          ))}
        </div>

        <div className="p-8 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <h3 className="text-xl font-bold text-white mb-2">{useCases[activeSegment].title}</h3>
            <p className="text-slate-300 text-sm leading-relaxed mb-4">{useCases[activeSegment].description}</p>
            <div className="flex flex-wrap gap-2">
              {useCases[activeSegment].tags.map((tag) => (
                <span key={tag} className="text-xs text-emerald-300 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800">
                  ✓ {tag}
                </span>
              ))}
            </div>
          </div>

          <button
            onClick={() => navigate("signup")}
            className="whitespace-nowrap px-6 py-3 rounded-xl text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors flex items-center gap-2"
          >
            <span>Start Workspace</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────────── */}
      <footer className="py-8 border-t border-slate-900 bg-slate-950 text-slate-500 text-xs">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <FolderOpen className="w-4 h-4 text-emerald-600" />
            <span className="font-bold text-white text-sm">MediaForge</span>
            <span>— AI-Powered Media Production Platform</span>
          </div>

          <div className="flex items-center gap-4 text-slate-400">
            <button
              onClick={() => setLegalModal("privacy")}
              className="hover:text-emerald-400 transition-colors underline underline-offset-2"
            >
              Privacy Policy
            </button>
            <span>•</span>
            <button
              onClick={() => setLegalModal("terms")}
              className="hover:text-emerald-400 transition-colors underline underline-offset-2"
            >
              Terms of Use
            </button>
            <span>•</span>
            <span>© {new Date().getFullYear()} MediaForge. All rights reserved.</span>
          </div>
        </div>
      </footer>

      {/* ── Legal Modals ─────────────────────────────────────────────────── */}
      {legalModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ background: "rgba(0,0,0,0.75)", backdropFilter: "blur(4px)" }}
          onClick={() => setLegalModal(null)}
        >
          <div
            className="bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl w-full max-w-2xl max-h-[80vh] flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
              <h2 className="text-white font-semibold text-lg">
                {legalModal === "privacy" ? "Privacy Policy" : "Terms of Use"}
              </h2>
              <button
                onClick={() => setLegalModal(null)}
                className="text-slate-400 hover:text-white transition-colors text-xl leading-none"
              >
                ✕
              </button>
            </div>

            {/* Modal body */}
            <div className="overflow-y-auto px-6 py-5 text-slate-300 text-sm space-y-4 leading-relaxed">
              {legalModal === "privacy" ? (
                <>
                  <p className="text-slate-400 text-xs">Last updated: {new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })}</p>
                  <p>MediaForge (&quot;we&quot;, &quot;us&quot;, or &quot;our&quot;) is committed to protecting your personal information. This Privacy Policy explains what data we collect, how we use it, and your rights.</p>

                  <h3 className="text-white font-semibold mt-4">1. Information We Collect</h3>
                  <ul className="list-disc pl-5 space-y-1 text-slate-400">
                    <li><strong className="text-slate-300">Account data:</strong> Name, email address, and password (stored as a one-way Argon2 hash — we never see your plain password).</li>
                    <li><strong className="text-slate-300">Media files:</strong> Videos, audio recordings, and documents you upload for processing.</li>
                    <li><strong className="text-slate-300">Generated content:</strong> Transcripts, AI-generated text, narrations, and social posts produced on your behalf.</li>
                    <li><strong className="text-slate-300">Usage data:</strong> Log entries and API request metadata used solely for reliability monitoring.</li>
                    <li><strong className="text-slate-300">OAuth data:</strong> If you sign in with Google, we receive your name and email from Google. We do not store Google OAuth tokens.</li>
                  </ul>

                  <h3 className="text-white font-semibold mt-4">2. How We Use Your Information</h3>
                  <ul className="list-disc pl-5 space-y-1 text-slate-400">
                    <li>To operate and deliver MediaForge services to you.</li>
                    <li>To process media and generate AI-powered content on your behalf.</li>
                    <li>To send transactional emails (e.g., password reset) via Gmail SMTP.</li>
                    <li>To detect and prevent fraud, abuse, or security incidents.</li>
                    <li>We do <strong className="text-slate-300">not</strong> sell, rent, or share your personal data with third parties for advertising purposes.</li>
                  </ul>

                  <h3 className="text-white font-semibold mt-4">3. Data Storage &amp; Security</h3>
                  <p>Your files are stored in isolated, access-controlled object storage. All API communications are encrypted in transit (TLS). Access tokens are short-lived (15 minutes) and refresh tokens expire after 7 days. Revoked tokens are immediately blacklisted so stolen tokens cannot be replayed.</p>

                  <h3 className="text-white font-semibold mt-4">4. Data Retention</h3>
                  <p>Your data is retained as long as your account is active. You may delete your account and all associated data at any time by contacting us. Media files are purged within 30 days of account deletion.</p>

                  <h3 className="text-white font-semibold mt-4">5. Your Rights</h3>
                  <p>Depending on your jurisdiction (including GDPR, CCPA), you may have rights to access, correct, export, or erase your personal data. To exercise these rights, contact us at <span className="text-emerald-400">privacy@mediaforge.app</span>.</p>

                  <h3 className="text-white font-semibold mt-4">6. Changes to This Policy</h3>
                  <p>We may update this policy periodically. Significant changes will be communicated via email or an in-app notice. Continued use of MediaForge after changes constitutes acceptance.</p>
                </>
              ) : (
                <>
                  <p className="text-slate-400 text-xs">Last updated: {new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })}</p>
                  <p>By using MediaForge you agree to these Terms of Use. Please read them carefully.</p>

                  <h3 className="text-white font-semibold mt-4">1. Acceptance of Terms</h3>
                  <p>These Terms constitute a legally binding agreement between you and MediaForge. If you do not agree, do not use the platform.</p>

                  <h3 className="text-white font-semibold mt-4">2. Permitted Use</h3>
                  <ul className="list-disc pl-5 space-y-1 text-slate-400">
                    <li>You must be at least 13 years old to use MediaForge.</li>
                    <li>You may use MediaForge only for lawful purposes and in accordance with these Terms.</li>
                    <li>You are responsible for all content you upload and generate through the platform.</li>
                  </ul>

                  <h3 className="text-white font-semibold mt-4">3. Prohibited Activities</h3>
                  <ul className="list-disc pl-5 space-y-1 text-slate-400">
                    <li>Uploading content that infringes intellectual property rights.</li>
                    <li>Using the platform to generate illegal, harmful, or deceptive content.</li>
                    <li>Attempting to circumvent security controls, rate limits, or authentication mechanisms.</li>
                    <li>Using automated scripts to scrape, abuse, or overload the API (DDoS).</li>
                    <li>Impersonating other persons or entities.</li>
                  </ul>

                  <h3 className="text-white font-semibold mt-4">4. Intellectual Property</h3>
                  <p>You retain ownership of all media files you upload. AI-generated content produced using your inputs is yours to use. MediaForge retains no license to your content beyond what is necessary to deliver the service.</p>

                  <h3 className="text-white font-semibold mt-4">5. Disclaimer of Warranties</h3>
                  <p>MediaForge is provided &quot;as is&quot; without warranties of any kind. We do not guarantee uninterrupted service, error-free AI outputs, or suitability for any particular purpose.</p>

                  <h3 className="text-white font-semibold mt-4">6. Limitation of Liability</h3>
                  <p>To the maximum extent permitted by law, MediaForge shall not be liable for any indirect, incidental, or consequential damages arising from your use of the platform.</p>

                  <h3 className="text-white font-semibold mt-4">7. Termination</h3>
                  <p>We reserve the right to suspend or terminate accounts that violate these Terms, with or without prior notice. You may close your account at any time.</p>

                  <h3 className="text-white font-semibold mt-4">8. Governing Law</h3>
                  <p>These Terms shall be governed by applicable law. Disputes shall be resolved through binding arbitration or in the courts of competent jurisdiction.</p>

                  <h3 className="text-white font-semibold mt-4">9. Contact</h3>
                  <p>For questions about these Terms, contact us at <span className="text-emerald-400">legal@mediaforge.app</span>.</p>
                </>
              )}
            </div>

            <div className="px-6 py-4 border-t border-slate-800">
              <button
                onClick={() => setLegalModal(null)}
                className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium transition-colors"
              >
                I Understand
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
