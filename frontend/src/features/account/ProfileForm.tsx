import { useState } from "react";
import { Api, Failure, message } from "@/lib/api";
import {
  CityValues,
  DietValues,
  AllergenValues,
  type ProfileView,
  type ProfileInput,
  type City,
  type Diet,
} from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { paise } from "@/lib/money";
export const diets = {
  veg: "Vegetarian",
  nonveg: "All diets",
  jain: "Jain",
  eggetarian: "Vegetarian + egg",
};
export function ProfileForm({
  api,
  profile,
  saved,
}: {
  api: Api;
  profile?: ProfileView;
  saved: (profile: ProfileView) => void;
}) {
  const [selectedCity, setSelectedCity] = useState<City | "">(
    profile?.city ?? "",
  );
  const savedAddress =
    profile?.address?.city === selectedCity ? profile.address : null;
  const [address, setAddress] = useState(!!profile?.address);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [amount, setAmount] = useState(""),
    [allergy, setAllergy] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const field = (name: string) => String(data.get(name) ?? "").trim();
    const city = field("city") as City;
    const budget = paise(field("budget"));
    setError("");
    setAmount("");
    setAllergy("");
    if (budget === null) {
      setAmount(
        "Enter a nonnegative rupee amount with up to two decimal places.",
      );
      return;
    }
    const input: ProfileInput = {
      city,
      diet: field("diet") as Diet,
      allergens: data.getAll("allergens").map(String),
      default_budget_paise: budget,
      address: address
        ? {
            city,
            label: field("label"),
            street: field("street"),
            locality: field("locality"),
          }
        : null,
    };
    setBusy(true);
    try {
      saved(await api.request<ProfileView>("/profile", "PUT", input));
    } catch (e) {
      if (e instanceof Failure && e.error.code === "UNKNOWN_ALLERGEN")
        setAllergy(message(e));
      else setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="prefs" onSubmit={submit}>
      <div className="fields">
        <label>
          City
          <select
            required
            name="city"
            value={selectedCity}
            onChange={(e) => {
              const next = e.target.value as City | "";
              setSelectedCity(next);
              setAddress(profile?.address?.city === next);
            }}
          >
            <option value="">Choose city</option>
            {CityValues.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <label>
          Diet
          <select required name="diet" defaultValue={profile?.diet ?? ""}>
            <option value="">Choose diet</option>
            {DietValues.map((d) => (
              <option key={d} value={d}>
                {diets[d]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <fieldset>
        <legend>Avoid allergens</legend>
        <div className="cluster chips-pick">
          {AllergenValues.map((a) => (
            <label className="check" key={a}>
              <input
                type="checkbox"
                name="allergens"
                value={a}
                defaultChecked={profile?.allergens.includes(a)}
              />
              {a.replace("_", " ")}
            </label>
          ))}
        </div>
        {allergy && <p role="alert">{allergy}</p>}
      </fieldset>
      <label>
        Default order budget (₹)
        <input
          required
          name="budget"
          inputMode="decimal"
          defaultValue={profile ? profile.default_budget_paise / 100 : ""}
        />
        {amount && <span role="alert">{amount}</span>}
      </label>
      {!savedAddress && (
        <label className="check">
          <input
            type="checkbox"
            checked={address}
            onChange={(e) => setAddress(e.target.checked)}
          />
          Add delivery address
        </label>
      )}
      {address ? (
        <fieldset key={selectedCity} className="stack">
          <legend>Delivery address in selected city</legend>
          <label>
            Street address
            <input
              name="street"
              maxLength={200}
              required
              defaultValue={savedAddress?.street}
            />
          </label>
          <div className="fields">
            <label>
              Address label
              <input
                name="label"
                maxLength={64}
                required
                defaultValue={savedAddress?.label}
              />
            </label>
            <label>
              Locality
              <input
                name="locality"
                maxLength={100}
                required
                defaultValue={savedAddress?.locality}
              />
            </label>
          </div>
          {savedAddress && !savedAddress.serviceable && (
            <p role="alert">
              Delivery unavailable. Update the address to review an order.
            </p>
          )}
        </fieldset>
      ) : (
        <small>Browse by city now. Add an address before review.</small>
      )}
      {error && <p role="alert">{error}</p>}
      <Button className="save" disabled={busy} type="submit">
        {busy ? "Saving…" : "Save preferences"}
      </Button>
    </form>
  );
}
