import { usePortal } from "@/lib/portal-store";
import { ContractorView } from "./contractor-view";
import { EngineerView } from "./engineer-view";
import { Frame } from "./frame";
import { InspectorView } from "./inspector-view";
import { ManagerView } from "./manager-view";

export function Portal() {
  const role = usePortal((state) => state.person?.role);

  return (
    <Frame>
      {role === "inspector" ? <InspectorView /> : null}
      {role === "engineer" ? <EngineerView /> : null}
      {role === "manager" ? <ManagerView /> : null}
      {role === "contractor" ? <ContractorView /> : null}
    </Frame>
  );
}
