import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import App from '../App';

describe('App Component', () => {
  it('requires authentication before displaying the workspace', async () => {
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'OpsDesk sign in' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toBeInTheDocument();
    expect(screen.getByLabelText('Password')).toBeInTheDocument();
    expect(screen.queryByLabelText('Demo Persona')).not.toBeInTheDocument();
  });
});
