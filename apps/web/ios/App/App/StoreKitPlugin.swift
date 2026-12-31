import Foundation
import Capacitor
import StoreKit

@objc(StoreKitPlugin)
public class StoreKitPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "StoreKitPlugin"
    public let jsName = "StoreKit"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "purchase", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "restore", returnType: CAPPluginReturnPromise),
    ]

    @objc func purchase(_ call: CAPPluginCall) {
        guard let productId = call.getString("productId")?.trimmingCharacters(in: .whitespacesAndNewlines),
              !productId.isEmpty
        else {
            call.reject("A productId is required")
            return
        }

        Task {
            do {
                let products = try await Product.products(for: [productId])
                guard let product = products.first else {
                    call.reject("Unknown App Store product")
                    return
                }
                let result = try await product.purchase()
                switch result {
                case .success(let verification):
                    let transaction = try Self.checkVerified(verification)
                    let jws = verification.jwsRepresentation
                    await transaction.finish()
                    call.resolve([
                        "signedTransaction": jws,
                        "productId": transaction.productID,
                    ])
                case .userCancelled:
                    call.reject("Purchase cancelled", "CANCELLED")
                case .pending:
                    call.reject("Purchase is pending approval", "PENDING")
                @unknown default:
                    call.reject("Unknown purchase result")
                }
            } catch {
                call.reject(error.localizedDescription)
            }
        }
    }

    @objc func restore(_ call: CAPPluginCall) {
        Task {
            var tokens: [String] = []
            for await result in Transaction.currentEntitlements {
                do {
                    let transaction = try Self.checkVerified(result)
                    tokens.append(result.jwsRepresentation)
                    _ = transaction
                } catch {
                    continue
                }
            }
            call.resolve(["signedTransactions": tokens])
        }
    }

    private static func checkVerified<T>(_ result: VerificationResult<T>) throws -> T {
        switch result {
        case .unverified:
            throw NSError(
                domain: "StoreKitPlugin",
                code: 1,
                userInfo: [NSLocalizedDescriptionKey: "App Store transaction could not be verified"]
            )
        case .verified(let value):
            return value
        }
    }
}
