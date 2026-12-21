// The connection between the SwiftUI app and the ShopHelp agent (Appendix I).
import A2UICore
import BasicCatalogSwiftUI
import Foundation

struct ChatLine: Identifiable {
  let id = UUID()
  let fromUser: Bool
  let text: String
}

@MainActor
final class ShopHelpClient: ObservableObject {
  @Published var lines: [ChatLine] = []
  let processor = MessageProcessor(catalogs: BasicCatalogImplementation.allCatalogs)

  private let url: URL
  private let session = UUID().uuidString
  private let parser = MessageParser()

  init(url: URL = URL(string: "http://localhost:8000/chat")!) {
    self.url = url
    // Actions and errors alike go to the agent, one message at a time.
    processor.outboundListener = { [weak self] message in
      Task { @MainActor in await self?.post(["message": try plain(message)]) }
    }
  }

  /// Sends what the user typed.
  func say(_ text: String) async {
    lines.append(ChatLine(fromUser: true, text: text))
    await post(["text": text])
  }

  private func post(_ body: [String: Any]) async {
    do {
      var metadata: [String: Any] = [
        "a2uiRendererCapabilities": try plain(
          processor.getRendererCapabilities(options: .init(versions: [.v10])))
      ]
      if let dataModel = try processor.getRendererDataModel() {
        metadata["a2uiRendererDataModel"] = try plain(dataModel)
      }
      var all = body
      all["session"] = session
      all["metadata"] = metadata

      var request = URLRequest(url: url)
      request.httpMethod = "POST"
      request.setValue("application/json", forHTTPHeaderField: "Content-Type")
      request.httpBody = try JSONSerialization.data(withJSONObject: all)
      let (data, _) = try await URLSession.shared.data(for: request)

      let reply = try JSONSerialization.jsonObject(with: data) as? [String: Any] ?? [:]
      if let text = reply["text"] as? String, !text.isEmpty {
        lines.append(ChatLine(fromUser: false, text: text))
      }
      for message in reply["messages"] as? [Any] ?? [] {
        let json = try JSONSerialization.data(withJSONObject: message)
        processor.process(message: try parser.decode(jsonData: json))
      }
    } catch {
      print("ShopHelp: \(error)")
    }
  }
}

/// Turns any Encodable A2UI value into plain JSON objects for JSONSerialization.
private func plain(_ value: some Encodable) throws -> Any {
  try JSONSerialization.jsonObject(
    with: JSONEncoder().encode(value), options: .fragmentsAllowed)
}
