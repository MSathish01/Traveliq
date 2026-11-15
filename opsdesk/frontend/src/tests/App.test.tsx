import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import App from '../App';

describe('App Component', () => {
  it('renders OpsDesk heading and brand elements', () => {
    render(<App />);
    expect(screen.getAllByText('OpsDesk').length).toBeGreaterThan(0);
    expect(
      screen.getByText(/Context-rich operations ticketing platform/i)
    ).toBeInTheDocument();
  });

  it('renders all status badges', () => {
    render(<App />);
    const badges = screen.getAllByTestId('status-badge');
    expect(badges.length).toBeGreaterThanOrEqual(6);
  });
});
