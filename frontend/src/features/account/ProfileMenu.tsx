import { Menu } from "@base-ui/react/menu";
import {
  BookOpen,
  ChevronDown,
  Heart,
  LogOut,
  Plug,
  SlidersHorizontal,
  UserRound,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import type { ProfileView } from "@/lib/generated/contracts";
import { inr } from "@/lib/money";
import { diets } from "./ProfileForm";

export type Panel = "preferences" | "habits" | "access";

// The profile button's menu. Each concern opens its own dialog.
export function ProfileMenu({
  profile,
  disabled,
  habits,
  open,
  signOut,
}: {
  profile: ProfileView;
  disabled: boolean;
  habits: boolean;
  open: (panel: Panel) => void;
  signOut: () => void;
}) {
  return (
    <Menu.Root modal={false}>
      <Menu.Trigger
        disabled={disabled}
        render={<Button variant="outline" className="pill me" />}
        aria-label={"Profile, " + profile.city}
      >
        <UserRound />
        <span>Profile</span>
        <ChevronDown className="chevron" />
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Positioner className="usermenu-spot" sideOffset={8} align="end">
          <Menu.Popup className="usermenu">
            <div className="usermenu-head">
              <strong>
                {profile.city} · {diets[profile.diet]}
              </strong>
              <small>
                Order budget {inr(profile.default_budget_paise)}
                {profile.allergens.length > 0 &&
                  " · avoids " +
                    profile.allergens.join(", ").replaceAll("_", " ")}
              </small>
            </div>
            <Menu.Item
              className="usermenu-item"
              onClick={() => open("preferences")}
            >
              <SlidersHorizontal />
              Preferences
            </Menu.Item>
            {habits && (
              <Menu.Item
                className="usermenu-item"
                onClick={() => open("habits")}
              >
                <Heart />
                Food habits
              </Menu.Item>
            )}
            <Menu.Item className="usermenu-item" onClick={() => open("access")}>
              <Plug />
              MCP access
            </Menu.Item>
            <Menu.LinkItem
              className="usermenu-item"
              href="/docs"
              target="_blank"
              rel="noreferrer"
            >
              <BookOpen />
              Docs
            </Menu.LinkItem>
            <Menu.Separator className="usermenu-line" />
            <Menu.Item className="usermenu-item out" onClick={signOut}>
              <LogOut />
              Sign out
            </Menu.Item>
          </Menu.Popup>
        </Menu.Positioner>
      </Menu.Portal>
    </Menu.Root>
  );
}
