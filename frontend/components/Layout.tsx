import { ReactNode, useState } from 'react';
import Link from 'next/link';

interface LayoutProps {
  children: ReactNode;
  title?: string;
  showHeader?: boolean;
  onLogout?: () => void;
  userName?: string;
}

export default function Layout({
  children,
  title,
  showHeader = true,
  onLogout,
  userName,
}: LayoutProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="flex flex-col min-h-screen bg-gray-50">
      {showHeader && (
        <header className="bg-white border-b border-gray-200 sticky top-0 z-50 shadow-sm">
          <div className="px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center h-16 md:h-20">
              {/* Logo */}
              <div className="flex items-center flex-shrink-0">
                <Link href="/dashboard">
                  <span className="text-xl sm:text-2xl font-bold text-gray-900 cursor-pointer">
                    TaskFlow
                  </span>
                </Link>
              </div>

              {/* Desktop Navigation */}
              <div className="hidden md:flex items-center gap-4">
                {userName && (
                  <span className="text-sm text-gray-600">Welcome, {userName}</span>
                )}
                {onLogout && (
                  <button
                    onClick={onLogout}
                    className="bg-red-600 hover:bg-red-700 active:bg-red-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition min-h-touch"
                  >
                    Logout
                  </button>
                )}
              </div>

              {/* Mobile Menu Button */}
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="md:hidden p-2 rounded-lg hover:bg-gray-100 active:bg-gray-200 transition min-h-touch-sm min-w-touch-sm flex items-center justify-center"
                aria-label="Toggle menu"
                aria-expanded={mobileMenuOpen}
              >
                <svg
                  className="w-6 h-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  {mobileMenuOpen ? (
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  ) : (
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M4 6h16M4 12h16M4 18h16"
                    />
                  )}
                </svg>
              </button>
            </div>

            {/* Mobile Menu */}
            {mobileMenuOpen && (
              <nav className="md:hidden pb-4 border-t border-gray-200 mt-4">
                {userName && (
                  <div className="px-4 py-3 text-sm text-gray-600 border-b border-gray-100">
                    Welcome, {userName}
                  </div>
                )}
                {onLogout && (
                  <button
                    onClick={() => {
                      onLogout();
                      setMobileMenuOpen(false);
                    }}
                    className="w-full text-left bg-red-600 hover:bg-red-700 active:bg-red-800 text-white px-4 py-3 rounded-lg text-sm font-medium transition mt-2 min-h-touch"
                  >
                    Logout
                  </button>
                )}
              </nav>
            )}
          </div>
        </header>
      )}

      {/* Main Content */}
      <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 md:py-8 w-full">
        {title && (
          <h1 className="text-responsive-xl font-bold text-gray-900 mb-6">
            {title}
          </h1>
        )}
        {children}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-auto">
        <div className="px-4 sm:px-6 lg:px-8 py-4 md:py-6 text-center text-sm text-gray-600">
          <p>© 2024 TaskFlow. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
