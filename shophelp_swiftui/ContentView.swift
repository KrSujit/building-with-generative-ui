import A2UICore
import A2UISwiftUI
import BasicCatalogSwiftUI
import SwiftUI

struct ContentView: View {
  @StateObject private var client = ShopHelpClient()
  @State private var draft = ""

  var body: some View {
    VStack {
      ScrollView {
        VStack(alignment: .leading, spacing: 8) {
          ForEach(client.lines) { line in
            Text(line.text)
              .padding(10)
              .background(line.fromUser ? Color.indigo.opacity(0.15) : Color.gray.opacity(0.12))
              .clipShape(RoundedRectangle(cornerRadius: 12))
              .frame(maxWidth: .infinity, alignment: line.fromUser ? .trailing : .leading)
          }
          SurfaceList(group: client.processor.surfaceGroupModel)
        }
        .padding()
      }
      HStack {
        TextField("Ask about an order", text: $draft)
          .textFieldStyle(.roundedBorder)
          .onSubmit(send)
        Button("Send", action: send)
      }
      .padding()
    }
    .tint(.indigo)
  }

  private func send() {
    let text = draft.trimmingCharacters(in: .whitespaces)
    guard !text.isEmpty else { return }
    draft = ""
    Task { await client.say(text) }
  }
}

/// Draws every surface the agent has created, and redraws when one comes or goes.
struct SurfaceList: View {
  @ObservedObject var group: SurfaceGroupModel

  var body: some View {
    ForEach(group.surfacesMap.keys.sorted(), id: \.self) { id in
      if let surface = group.surfacesMap[id] {
        Surface.makeWithBasicCatalogs(viewModel: surface)
      }
    }
  }
}
