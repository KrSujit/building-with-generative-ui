# ShopHelp for iPhone, iPad and Mac (Chapter 19)

Add these three files to a new SwiftUI app in Xcode (iOS 17 or macOS 14 or later),
then add the A2UI package: File > Add Package Dependencies, enter
https://github.com/a2ui-project/a2ui, choose version 0.13.0 (Up to Next Minor
Version), and add the products A2UISwiftCore, A2UISwiftUI, BasicCatalog and
BasicCatalogSwiftUI to the app target.

`ShopHelpButtonStyle.swift` is Listing 19.7, the brand's button style; its
comment shows the two lines that apply it in `ContentView.swift`.

Run the agent from Chapter 18 first: `python shophelp_server.py`.

These files follow the APIs documented in the package's READMEs for 0.13.0.
Unlike the web and Flutter clients, they were not compiled for the book,
because that needs a Mac with Xcode. If something does not compile with your
version of the package, compare with `swift/sample` in the A2UI repository.
