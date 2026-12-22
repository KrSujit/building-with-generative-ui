import A2UISwiftUI
import SwiftUI

/// ShopHelp's brand look for A2UI buttons (Chapter 19, Listing 19.7).
///
/// Apply it once, above the surfaces, for example in ContentView:
///
///     SurfaceList(group: client.processor.surfaceGroupModel)
///       .a2uiButtonStyle(ShopHelpButtonStyle())
///       .a2uiCardStyle(.elevated)
struct ShopHelpButtonStyle: A2UIButtonStyle {
  func makeBody(configuration: Configuration) -> some View {
    let primary = configuration.variant == .primary
    configuration.label
      .padding(.horizontal, 16)
      .padding(.vertical, 10)
      .background(primary ? Color.indigo : Color.clear)
      .foregroundStyle(primary ? Color.white : Color.indigo)
      .clipShape(RoundedRectangle(cornerRadius: 12))
      .opacity(configuration.isDisabled ? 0.5 : (configuration.isPressed ? 0.8 : 1))
  }
}
