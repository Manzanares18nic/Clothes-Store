import { render, screen } from "@testing-library/react";

import { App } from "./App";

describe("App", () => {
  it("muestra el título del negocio", () => {
    render(<App />);
    expect(
      screen.getByRole("heading", { name: /Pulpería Ciber Villa Holanda/i })
    ).toBeInTheDocument();
  });
});
