import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../lib/auth";

const navLink = ({ isActive }: { isActive: boolean }) =>
  `rounded-full px-3 py-1.5 text-sm font-medium transition ${
    isActive ? "bg-brand-100 text-brand-800" : "text-ink/70 hover:bg-ink/5 hover:text-ink"
  }`;

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleSignOut() {
    await logout();
    navigate("/");
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-30 border-b border-ink/10 bg-paper/90 backdrop-blur">
        <nav className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3 sm:px-6">
          <Link to="/" className="mr-2 flex items-center gap-2">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-700 font-display text-lg font-bold text-white">
              S
            </span>
            <span className="text-lg font-semibold tracking-tight">TROVEXA</span>
          </Link>

          <div className="hidden items-center gap-1 md:flex">
            <NavLink to="/products" className={navLink}>
              Products
            </NavLink>
            <NavLink to="/orders" className={navLink}>
              Orders
            </NavLink>
            <NavLink to="/security-lab" className={navLink}>
              Security Lab
            </NavLink>
            {user?.role === "admin" ? (
              <NavLink to="/admin" className={navLink}>
                Admin
              </NavLink>
            ) : null}
          </div>

          <div className="ml-auto flex items-center gap-2">
            <Link to="/cart" className="btn-secondary px-4 py-2">
              Cart
            </Link>
            {user ? (
              <>
                <span className="hidden text-sm text-ink/70 sm:inline">
                  Hi, {user.full_name.split(" ")[0]}
                </span>
                <button
                  type="button"
                  className="btn-secondary px-4 py-2"
                  onClick={() => void handleSignOut()}
                >
                  Sign out
                </button>
              </>
            ) : (
              <Link to="/login" className="btn-primary px-4 py-2">
                Sign in
              </Link>
            )}
          </div>
        </nav>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-ink/10 bg-white/60">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-sm text-ink/60 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>TROVEXA — an application security testing target.</p>
          <p>Built for Azure WAF, DevSecOps, and API security practice.</p>
        </div>
      </footer>
    </div>
  );
}
