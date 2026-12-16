import { callable, definePlugin } from "@decky/api";
import { ButtonItem, Field, PanelSection, PanelSectionRow, staticClasses, ToggleField } from "@decky/ui";
import { useCallback, useEffect, useState } from "react";
import { VscDebugDisconnect } from "react-icons/vsc";

interface Device {
  id: string;
  name: string;
  reachable: boolean;
  paired: boolean;
  requested: boolean;   // we asked, waiting for the phone
  incoming: boolean;    // the phone asked, waiting for us
  key: string;
}

interface State {
  enabled: boolean;
  running: boolean;
  devices: Device[];
  error: string;
}

const getState = callable<[], State>("state");
const setEnabled = callable<[enabled: boolean], State>("set_enabled");
const act = callable<[device: string, action: "pair" | "accept" | "cancel" | "unpair"], string>("act");
const search = callable<[], string>("refresh");

function Content() {
  const [state, setState] = useState<State | null>(null);
  const [error, setError] = useState("");
  const refresh = useCallback(() => getState().then(setState).catch((e) => setError(String(e))), []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 2000);
    return () => clearInterval(timer);
  }, [refresh]);

  const run = (call: Promise<string>) => call.then(setError).catch((e) => setError(String(e))).then(refresh);
  const problem = error || state?.error;

  const row = (d: Device) => {
    if (d.incoming) {
      return (
        <>
          <PanelSectionRow>
            <ButtonItem layout="below" label={d.name} description={`Wants to pair. Key on the phone: ${d.key}`}
              onClick={() => run(act(d.id, "accept"))}>Accept</ButtonItem>
          </PanelSectionRow>
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => run(act(d.id, "cancel"))}>Reject</ButtonItem>
          </PanelSectionRow>
        </>
      );
    }
    if (d.requested) {
      return (
        <PanelSectionRow>
          <ButtonItem layout="below" label={d.name} description={`Accept on the phone. Key: ${d.key}`}
            onClick={() => run(act(d.id, "cancel"))}>Cancel</ButtonItem>
        </PanelSectionRow>
      );
    }
    return (
      <PanelSectionRow>
        <ButtonItem layout="below" label={d.name}
          description={d.paired ? (d.reachable ? "Connected" : "Paired, not connected") : "Not paired"}
          onClick={() => run(act(d.id, d.paired ? "unpair" : "pair"))}>{d.paired ? "Unpair" : "Pair"}</ButtonItem>
      </PanelSectionRow>
    );
  };

  return (
    <>
      <PanelSection>
        <PanelSectionRow>
          <ToggleField label="Enable" description="Lets paired phones control this device in Game Mode"
            checked={state?.enabled ?? false} disabled={!state}
            onChange={(e) => { setEnabled(e).then(setState).catch((x) => setError(String(x))); }} />
        </PanelSectionRow>
        {problem ? <PanelSectionRow><Field label="Problem" description={problem} /></PanelSectionRow> : null}
      </PanelSection>
      {state?.running ? (
        <PanelSection title="Devices">
          {state.devices.map((d) => <div key={d.id}>{row(d)}</div>)}
          {state.devices.length === 0 ? (
            <PanelSectionRow>
              <Field label="No phone found" description="Open KDE Connect on the phone, on the same Wi-Fi" />
            </PanelSectionRow>
          ) : null}
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => run(search())}>Search again</ButtonItem>
          </PanelSectionRow>
        </PanelSection>
      ) : null}
    </>
  );
}

export default definePlugin(() => ({
  name: "KDE Connect",
  titleView: <div className={staticClasses.Title}>KDE Connect</div>,
  content: <Content />,
  icon: <VscDebugDisconnect />,
}));
