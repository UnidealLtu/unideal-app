import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="footer">
      <div className="container">
        <span>© {new Date().getFullYear()} unideal. All rights reserved.</span>
        <Link to="/privacy">Privacy</Link>
      </div>
    </footer>
  );
}